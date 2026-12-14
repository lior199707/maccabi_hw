from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Laterality(StrEnum):
    RIGHT = "right"
    LEFT = "left"
    BILATERAL = "bilateral"
    UNSPECIFIED = "unspecified"
    NOT_APPLICABLE = "not_applicable"


class PredictionMethod(StrEnum):
    # The problem closely matches one a physician already coded.
    LABELLED_EXAMPLE = "labelled_example"
    # No close precedent: LLM diagnosis, ICD retrieval and LLM selection.
    LLM_SELECTION = "llm_selection"


class Visit(BaseModel):
    """One clinical visit; `annotations` maps annotator id to codes in recorded order."""

    model_config = ConfigDict(extra="ignore")

    visit_id: str
    note_text: str = Field(min_length=1)
    annotations: dict[str, list[str]] = Field(default_factory=dict)


class DiagnosisHypothesis(BaseModel):
    """LLM reading of one clinical problem, used as the retrieval query."""

    model_config = ConfigDict(extra="ignore")

    evidence_quote: str = Field(description="Verbatim Hebrew span that supports the diagnosis")
    diagnosis_term: str = Field(description="The diagnosis in English ICD-10-CM terminology")
    alternative_terms: list[str] = Field(
        default_factory=list, description="Up to two other standard names for the same diagnosis"
    )
    laterality: Laterality = Laterality.NOT_APPLICABLE


class CodeSelection(BaseModel):
    model_config = ConfigDict(extra="ignore")

    code: str
    reasoning: str
    confidence: float = Field(ge=0.0, le=1.0)


class SelectionResult(BaseModel):
    model_config = ConfigDict(extra="ignore")

    selections: list[CodeSelection]


class PredictionDetails(BaseModel):
    """Signals behind a score, kept for audit and for calibrating the score later."""

    model_config = ConfigDict(extra="forbid")

    problem_text: str
    example_similarity: float | None = None
    example_visit_id: str | None = None
    diagnosis_term: str | None = None
    vote_agreement: float | None = None
    retrieval_rank: int | None = None
    reasoning: str | None = None


class CodePrediction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    score: float
    evidence: str
    description: str
    method: PredictionMethod
    needs_review: bool
    details: PredictionDetails


class VisitPrediction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    visit_id: str
    predictions: list[CodePrediction]
    candidate_codes: list[str] = Field(
        default_factory=list, description="Every code considered; used to measure retrieval recall"
    )
