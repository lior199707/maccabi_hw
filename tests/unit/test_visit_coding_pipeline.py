from __future__ import annotations

from collections.abc import Sequence
from typing import Any, cast

import pytest
from pydantic import BaseModel

from app.domain.icd_catalog import IcdCatalog
from app.domain.models import ExampleMatch, LabelledExample, RetrievedCandidate
from app.domain.visit_schemas import (
    CodeSelection,
    DiagnosisHypothesis,
    Laterality,
    PredictionMethod,
    SelectionResult,
)
from app.services.visit_coding_pipeline import VisitCodingParams, VisitCodingPipeline

BOILERPLATE = frozenset({"ביקור מרפאתי. בת N"})
NOTE = "ביקור מרפאתי. בת 33.\nסיבת הפנייה: שבר ברדיוס שמאל.\nתלונה נוספת שנבדקה: כאב ראש."
PARAMS = VisitCodingParams(
    example_match_threshold=0.9,
    example_neighbours=2,
    selection_votes=3,
    max_candidates=5,
    review_score_threshold=0.7,
)
HYPOTHESIS = DiagnosisHypothesis(
    evidence_quote="שבר ברדיוס שמאל",
    diagnosis_term="fracture of lower end of radius",
    alternative_terms=["distal radius fracture"],
    laterality=Laterality.LEFT,
)


class _FakeEmbedder:
    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [[float(position)] for position, _ in enumerate(texts)]


class _FakeExamples:
    """Returns the scripted matches for the problem at the queried position."""

    def __init__(self, matches_by_problem: list[list[ExampleMatch]]) -> None:
        self._matches = matches_by_problem

    def search(self, vector: Sequence[float], limit: int) -> list[ExampleMatch]:
        return self._matches[int(vector[0])][:limit]


class _FakeRetriever:
    def __init__(self, codes_by_query: dict[str, list[str]]) -> None:
        self._codes = codes_by_query
        self.queries: list[str] = []

    def retrieve(self, queries: Sequence[str]) -> list[RetrievedCandidate]:
        self.queries.extend(queries)
        codes = dict.fromkeys(code for query in queries for code in self._codes.get(query, []))
        return [RetrievedCandidate(code, 1.0, 1, 1) for code in codes]


class _ScriptedLlm:
    def __init__(self, votes: list[str | None]) -> None:
        self._votes = votes
        self.diagnosis_calls = 0
        self.allowed: list[str] = []

    def generate[T: BaseModel](
        self, system: str, user: str, response_model: type[T], schema: dict[str, Any] | None = None
    ) -> T:
        if response_model is DiagnosisHypothesis:
            self.diagnosis_calls += 1
            return cast(T, HYPOTHESIS)
        assert schema is not None
        self.allowed = schema["$defs"]["CodeSelection"]["properties"]["code"]["enum"]
        code = self._votes.pop(0)
        selections = [CodeSelection(code=code, reasoning="r", confidence=1.0)] if code else []
        return cast(T, SelectionResult(selections=selections))


def _match(visit_id: str, code: str, similarity: float) -> ExampleMatch:
    return ExampleMatch(LabelledExample(visit_id=visit_id, text="t", code=code), similarity)


def _pipeline(
    catalog: IcdCatalog, llm: _ScriptedLlm, examples: _FakeExamples, retriever: _FakeRetriever
) -> VisitCodingPipeline:
    return VisitCodingPipeline(
        llm, _FakeEmbedder(), examples, retriever, catalog, BOILERPLATE, PARAMS
    )


def test_close_precedent_is_reused_without_calling_the_llm(catalog: IcdCatalog) -> None:
    llm = _ScriptedLlm([])
    examples = _FakeExamples([[_match("V9", "S52.502A", 0.95)], [_match("V8", "R51.9", 0.97)]])

    result = _pipeline(catalog, llm, examples, _FakeRetriever({})).code_visit("V1", NOTE)

    assert [(p.code, p.score, p.method) for p in result.predictions] == [
        ("R51.9", 0.97, PredictionMethod.LABELLED_EXAMPLE),
        ("S52.502A", 0.95, PredictionMethod.LABELLED_EXAMPLE),
    ]
    assert result.predictions[0].evidence == "תלונה נוספת שנבדקה: כאב ראש."
    assert result.predictions[0].details.example_visit_id == "V8"
    assert not result.predictions[0].needs_review
    assert llm.diagnosis_calls == 0


def test_a_visit_is_never_its_own_precedent(catalog: IcdCatalog) -> None:
    llm = _ScriptedLlm([])
    own = _match("V1", "S52.502A", 1.0)
    examples = _FakeExamples([[own, _match("V9", "S52.501A", 0.93)], [own]])

    result = _pipeline(catalog, llm, examples, _FakeRetriever({})).code_visit("V1", NOTE)

    assert [p.code for p in result.predictions] == ["S52.501A"]


def test_llm_path_sends_every_wording_and_scores_by_vote_agreement(
    catalog: IcdCatalog,
) -> None:
    llm = _ScriptedLlm(["S52.502A", "S52.501A", "S52.502A"])
    examples = _FakeExamples([[_match("V9", "G43.009", 0.5)], []])
    retriever = _FakeRetriever(
        {
            "fracture of lower end of radius, left": ["S52.501"],
            "distal radius fracture, left": ["S52.502"],
        }
    )

    result = _pipeline(catalog, llm, examples, retriever).code_visit("V1", NOTE.split("\nתלונה")[0])

    assert retriever.queries == [
        "fracture of lower end of radius, left",
        "distal radius fracture, left",
    ]
    # Retrieved candidates first, then the weak precedent's code as an extra option.
    assert llm.allowed == ["S52.501A", "S52.501D", "S52.502A", "S52.502D", "G43.009"]
    (prediction,) = result.predictions
    assert prediction.code == "S52.502A"
    assert prediction.method is PredictionMethod.LLM_SELECTION
    assert prediction.score == pytest.approx(2 / 3)
    assert prediction.needs_review
    assert prediction.evidence == "שבר ברדיוס שמאל"
    assert prediction.details.diagnosis_term == "fracture of lower end of radius"
    assert prediction.details.retrieval_rank == 2
    assert "S52.502A" in result.candidate_codes and "G43.009" in result.candidate_codes


def test_llm_path_yields_nothing_when_no_vote_selects_a_code(catalog: IcdCatalog) -> None:
    llm = _ScriptedLlm([None, None, None])
    retriever = _FakeRetriever({"fracture of lower end of radius, left": ["S52.501"]})

    result = _pipeline(catalog, llm, _FakeExamples([[]]), retriever).code_visit(
        "V1", NOTE.split("\nתלונה")[0]
    )

    assert result.predictions == []


def test_note_with_no_problem_lines_gets_no_predictions(catalog: IcdCatalog) -> None:
    result = _pipeline(catalog, _ScriptedLlm([]), _FakeExamples([]), _FakeRetriever({})).code_visit(
        "V1", "ביקור מרפאתי. בת 33."
    )

    assert result.predictions == []
