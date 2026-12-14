from __future__ import annotations

from dataclasses import dataclass


class DomainError(Exception):
    """Base for all expected, application-level failures (exit code 1)."""


class IcdDataError(DomainError):
    """The ICD-10-CM source files or the persisted catalog are malformed or missing."""


class CaseDataError(DomainError):
    """A clinical case or prediction file failed validation."""


class LlmResponseError(DomainError):
    """The LLM returned a response that does not satisfy the requested schema."""


class IndexNotBuiltError(DomainError):
    """A retrieval artifact is missing; the build_index job has not run."""


@dataclass(frozen=True)
class SeventhCharacter:
    char: str
    meaning: str


@dataclass(frozen=True)
class IcdCode:
    """One node of the ICD-10-CM Tabular List, with notes inherited from its ancestors."""

    code: str
    description: str
    chapter: str
    section: str
    parent_code: str | None
    ancestor_descriptions: tuple[str, ...]
    inclusion_terms: tuple[str, ...]
    index_synonyms: tuple[str, ...]
    excludes1: tuple[str, ...]
    excludes2: tuple[str, ...]
    code_first: tuple[str, ...]
    use_additional_code: tuple[str, ...]
    code_also: tuple[str, ...]
    seventh_characters: tuple[SeventhCharacter, ...]
    billable_codes: tuple[str, ...]

    @property
    def is_billable_target(self) -> bool:
        return bool(self.billable_codes)


@dataclass(frozen=True)
class LabelledExample:
    """One clinical problem a physician coded, used as precedent for similar problems."""

    visit_id: str
    text: str
    code: str


@dataclass(frozen=True)
class ExampleMatch:
    example: LabelledExample
    similarity: float


@dataclass(frozen=True)
class ScoredCode:
    code: str
    score: float


@dataclass(frozen=True)
class RetrievedCandidate:
    """A candidate code with the per-stage ranks needed for retrieval diagnostics."""

    code: str
    score: float
    dense_rank: int | None
    lexical_rank: int | None
