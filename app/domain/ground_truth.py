from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from itertools import combinations

from app.domain.icd_catalog import IcdCatalog
from app.domain.icd_code_format import is_ancestor, normalize_code


class DisagreementKind(StrEnum):
    # Hard contradiction: an Excludes1 note forbids reporting the two codes together.
    EXCLUDES1 = "excludes1"
    # Same condition coded at two depths of the hierarchy; a specificity gap, not a contradiction.
    GRANULARITY = "granularity"
    # A code outside the catalog (typo, retired code, different ICD edition).
    UNKNOWN_CODE = "unknown_code"


@dataclass(frozen=True)
class Disagreement:
    kind: DisagreementKind
    annotator_a: str
    code_a: str
    annotator_b: str
    code_b: str


@dataclass(frozen=True)
class GroundTruth:
    codes: frozenset[str]
    disagreements: tuple[Disagreement, ...]
    mean_pairwise_jaccard: float | None

    @property
    def has_contradiction(self) -> bool:
        return any(d.kind is DisagreementKind.EXCLUDES1 for d in self.disagreements)


def build_ground_truth(
    annotations: Mapping[str, Sequence[str]], catalog: IcdCatalog
) -> GroundTruth:
    """Union the annotators' codes and report every piece of evidence against the union.

    The union is only a sound ground truth if annotators merely *omit* codes. This function does
    not assume that: Excludes1 pairs across annotators are surfaced as contradictions, and when
    one annotator coded an ancestor of another's code only the more specific code is kept.
    """
    by_annotator = {
        annotator: {normalize_code(code) for code in codes}
        for annotator, codes in annotations.items()
    }
    disagreements = [
        Disagreement(DisagreementKind.UNKNOWN_CODE, annotator, code, annotator, code)
        for annotator, codes in sorted(by_annotator.items())
        for code in sorted(codes)
        if not catalog.is_known(code)
    ]
    for (annotator_a, codes_a), (annotator_b, codes_b) in combinations(
        sorted(by_annotator.items()), 2
    ):
        for code_a in sorted(codes_a):
            for code_b in sorted(codes_b):
                kind = _classify_pair(code_a, code_b, catalog)
                if kind is not None:
                    disagreements.append(
                        Disagreement(kind, annotator_a, code_a, annotator_b, code_b)
                    )

    union = set().union(*by_annotator.values()) if by_annotator else set()
    most_specific = frozenset(
        code for code in union if not any(is_ancestor(code, other) for other in union)
    )
    return GroundTruth(
        codes=most_specific,
        disagreements=tuple(disagreements),
        mean_pairwise_jaccard=_mean_pairwise_jaccard(list(by_annotator.values())),
    )


def _classify_pair(code_a: str, code_b: str, catalog: IcdCatalog) -> DisagreementKind | None:
    if is_ancestor(code_a, code_b) or is_ancestor(code_b, code_a):
        return DisagreementKind.GRANULARITY
    if catalog.is_known(code_a) and catalog.is_known(code_b):
        if catalog.excludes1_conflict(code_a, code_b):
            return DisagreementKind.EXCLUDES1
    return None


def _mean_pairwise_jaccard(code_sets: Sequence[set[str]]) -> float | None:
    pairs = list(combinations(code_sets, 2))
    if not pairs:
        return None
    return sum(len(a & b) / len(a | b) if a | b else 1.0 for a, b in pairs) / len(pairs)
