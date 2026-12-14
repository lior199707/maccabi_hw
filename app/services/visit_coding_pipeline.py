from __future__ import annotations

import logging
import random
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from app.domain.candidate_formatting import format_code_evidence
from app.domain.icd_catalog import IcdCatalog
from app.domain.models import ExampleMatch, IcdCode, RetrievedCandidate
from app.domain.pipeline_ports import Embedder, StructuredLlm
from app.domain.visit_prompts import (
    DIAGNOSIS_SYSTEM_PROMPT,
    VISIT_SELECTION_SYSTEM_PROMPT,
    CodedPrecedent,
    build_diagnosis_prompt,
    build_visit_selection_prompt,
)
from app.domain.visit_schemas import (
    CodePrediction,
    CodeSelection,
    DiagnosisHypothesis,
    Laterality,
    PredictionDetails,
    PredictionMethod,
    SelectionResult,
    VisitPrediction,
)
from app.domain.visit_segmentation import contains_quote, segment_problems

logger = logging.getLogger(__name__)

_SCHEMA_DEFS_KEY = "$defs"
_CODE_FIELD = "code"
_SIDED = frozenset({Laterality.RIGHT, Laterality.LEFT, Laterality.BILATERAL})


class CandidateRetriever(Protocol):
    def retrieve(self, queries: Sequence[str]) -> list[RetrievedCandidate]: ...


class ExampleIndex(Protocol):
    def search(self, vector: Sequence[float], limit: int) -> list[ExampleMatch]: ...


@dataclass(frozen=True)
class VisitCodingParams:
    example_match_threshold: float
    example_neighbours: int
    selection_votes: int
    max_candidates: int
    review_score_threshold: float


class VisitCodingPipeline:
    """One code per clinical problem: reuse a physician's precedent, otherwise reason with the LLM.

    Path 1 (labelled example): the problem is nearly identical to one a physician already coded.
    Path 2 (LLM): diagnose the problem in English, retrieve ICD candidates, select by vote.
    """

    def __init__(
        self,
        llm: StructuredLlm,
        embedder: Embedder,
        examples: ExampleIndex,
        retriever: CandidateRetriever,
        catalog: IcdCatalog,
        boilerplate: frozenset[str],
        params: VisitCodingParams,
    ) -> None:
        self._llm = llm
        self._embedder = embedder
        self._examples = examples
        self._retriever = retriever
        self._catalog = catalog
        self._boilerplate = boilerplate
        self._params = params

    def code_visit(self, visit_id: str, note_text: str) -> VisitPrediction:
        problems = segment_problems(note_text, self._boilerplate)
        vectors = self._embedder.embed(problems) if problems else []
        best: dict[str, CodePrediction] = {}
        considered: dict[str, None] = {}
        for problem, vector in zip(problems, vectors, strict=True):
            # A visit must never be its own precedent, or evaluation would leak the answer.
            neighbours = [
                match
                for match in self._examples.search(vector, self._params.example_neighbours + 1)
                if match.example.visit_id != visit_id
            ][: self._params.example_neighbours]
            considered.update(dict.fromkeys(match.example.code for match in neighbours))
            if neighbours and neighbours[0].similarity >= self._params.example_match_threshold:
                prediction = self._from_example(problem, neighbours[0])
            else:
                prediction = self._from_llm(problem, neighbours, considered)
            if prediction is not None and (
                prediction.code not in best or prediction.score > best[prediction.code].score
            ):
                best[prediction.code] = prediction

        predictions = sorted(best.values(), key=lambda p: (-p.score, p.code))
        logger.info(
            "visit coded",
            extra={
                "visit_id": visit_id,
                "problem_count": len(problems),
                "code_count": len(predictions),
                "llm_path_count": sum(
                    p.method is PredictionMethod.LLM_SELECTION for p in predictions
                ),
            },
        )
        return VisitPrediction(
            visit_id=visit_id, predictions=predictions, candidate_codes=list(considered)
        )

    def _from_example(self, problem: str, match: ExampleMatch) -> CodePrediction:
        return self._prediction(
            code=match.example.code,
            score=match.similarity,
            evidence=problem,
            method=PredictionMethod.LABELLED_EXAMPLE,
            details=PredictionDetails(
                problem_text=problem,
                example_similarity=match.similarity,
                example_visit_id=match.example.visit_id,
            ),
        )

    def _from_llm(
        self, problem: str, neighbours: list[ExampleMatch], considered: dict[str, None]
    ) -> CodePrediction | None:
        precedents = [
            CodedPrecedent(
                problem_text=match.example.text,
                code=match.example.code,
                description=self._catalog.node_for(match.example.code).description,
            )
            for match in neighbours
            if self._catalog.is_known(match.example.code)
        ]
        hypothesis = self._llm.generate(
            DIAGNOSIS_SYSTEM_PROMPT,
            build_diagnosis_prompt(problem, precedents),
            DiagnosisHypothesis,
        )
        nodes = self._candidates(hypothesis, neighbours)
        if not nodes:
            return None
        rank_by_code = {
            code: rank
            for rank, node in enumerate(nodes, start=1)
            for code in self._catalog.selectable_codes(node.code)
        }
        considered.update(dict.fromkeys(rank_by_code))
        votes = self._vote(problem, hypothesis, nodes, list(rank_by_code), precedents)
        if not votes:
            return None
        # Every problem has a code, so the plurality answer is kept even without a majority;
        # the low agreement is carried in the score and sends it to review.
        code, ballots = max(votes.items(), key=lambda item: len(item[1]))
        agreement = len(ballots) / self._params.selection_votes
        evidence = (
            hypothesis.evidence_quote
            if contains_quote(problem, hypothesis.evidence_quote)
            else problem
        )
        return self._prediction(
            code=code,
            score=agreement,
            evidence=evidence,
            method=PredictionMethod.LLM_SELECTION,
            details=PredictionDetails(
                problem_text=problem,
                example_similarity=neighbours[0].similarity if neighbours else None,
                diagnosis_term=hypothesis.diagnosis_term,
                vote_agreement=agreement,
                retrieval_rank=rank_by_code.get(code),
                reasoning=ballots[0].reasoning,
            ),
        )

    def _candidates(
        self, hypothesis: DiagnosisHypothesis, neighbours: list[ExampleMatch]
    ) -> list[IcdCode]:
        """ICD candidates for every wording of the diagnosis, plus the precedents' codes."""
        side = f", {hypothesis.laterality}" if hypothesis.laterality in _SIDED else ""
        terms = [hypothesis.diagnosis_term, *hypothesis.alternative_terms]
        queries = [f"{term}{side}" for term in dict.fromkeys(t.strip() for t in terms) if term]
        if not queries:
            return []
        retrieved = self._retriever.retrieve(queries)[: self._params.max_candidates]
        codes = [candidate.code for candidate in retrieved]
        for match in neighbours:
            if self._catalog.is_known(match.example.code):
                node_code = self._catalog.node_for(match.example.code).code
                if node_code not in codes:
                    codes.append(node_code)
        return [self._catalog.node_for(code) for code in codes]

    def _vote(
        self,
        problem: str,
        hypothesis: DiagnosisHypothesis,
        nodes: list[IcdCode],
        allowed_codes: list[str],
        precedents: list[CodedPrecedent],
    ) -> dict[str, list[CodeSelection]]:
        """Ask several times with the candidates reordered; a stable answer is a decision."""
        schema = _selection_schema(allowed_codes)
        shuffler = random.Random(problem)
        votes: dict[str, list[CodeSelection]] = {}
        for round_number in range(self._params.selection_votes):
            ordered = list(nodes)
            if round_number:
                shuffler.shuffle(ordered)
            selection = self._llm.generate(
                VISIT_SELECTION_SYSTEM_PROMPT,
                build_visit_selection_prompt(problem, hypothesis, ordered, precedents),
                SelectionResult,
                schema=schema,
            )
            if selection.selections:
                first = selection.selections[0]
                votes.setdefault(first.code, []).append(first)
        return votes

    def _prediction(
        self,
        code: str,
        score: float,
        evidence: str,
        method: PredictionMethod,
        details: PredictionDetails,
    ) -> CodePrediction:
        known = self._catalog.is_known(code)
        return CodePrediction(
            code=code,
            score=score,
            evidence=evidence,
            description=format_code_evidence(self._catalog.node_for(code)) if known else "",
            method=method,
            needs_review=score < self._params.review_score_threshold or not known,
            details=details,
        )


def _selection_schema(allowed_codes: list[str]) -> dict[str, Any]:
    schema = SelectionResult.model_json_schema()
    properties = schema[_SCHEMA_DEFS_KEY][CodeSelection.__name__]["properties"]
    properties[_CODE_FIELD] = {"type": "string", "enum": allowed_codes}
    return schema
