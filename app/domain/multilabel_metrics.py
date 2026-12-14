from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class PrecisionRecallF1:
    precision: float
    recall: float
    f1: float


@dataclass(frozen=True)
class MultilabelReport:
    case_count: int
    micro: PrecisionRecallF1
    macro: PrecisionRecallF1
    exact_match_ratio: float
    mean_jaccard: float


def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def _prf(true_positive: int, false_positive: int, false_negative: int) -> PrecisionRecallF1:
    precision = _ratio(true_positive, true_positive + false_positive)
    recall = _ratio(true_positive, true_positive + false_negative)
    return PrecisionRecallF1(precision, recall, _ratio(2 * precision * recall, precision + recall))


def score_multilabel(
    gold: Mapping[str, frozenset[str]], predicted: Mapping[str, frozenset[str]]
) -> MultilabelReport:
    """Multi-label scores over cases keyed by case id.

    micro pools every (case, code) decision, so frequent codes dominate; macro averages per-code
    scores, so rare codes count as much as common ones. exact_match_ratio is subset accuracy:
    the share of cases whose predicted set equals the gold set exactly.
    """
    if gold.keys() != predicted.keys():
        missing = sorted(gold.keys() ^ predicted.keys())
        raise ValueError(f"gold and predicted cover different cases: {missing[:5]}")

    true_positive: Counter[str] = Counter()
    false_positive: Counter[str] = Counter()
    false_negative: Counter[str] = Counter()
    exact_matches = 0
    jaccard_sum = 0.0
    for case_id, gold_codes in gold.items():
        predicted_codes = predicted[case_id]
        true_positive.update(gold_codes & predicted_codes)
        false_positive.update(predicted_codes - gold_codes)
        false_negative.update(gold_codes - predicted_codes)
        exact_matches += gold_codes == predicted_codes
        union = gold_codes | predicted_codes
        jaccard_sum += len(gold_codes & predicted_codes) / len(union) if union else 1.0

    labels = sorted(true_positive.keys() | false_positive.keys() | false_negative.keys())
    per_label = [_prf(true_positive[c], false_positive[c], false_negative[c]) for c in labels]
    return MultilabelReport(
        case_count=len(gold),
        micro=_prf(
            sum(true_positive.values()), sum(false_positive.values()), sum(false_negative.values())
        ),
        macro=PrecisionRecallF1(
            precision=_ratio(sum(s.precision for s in per_label), len(per_label)),
            recall=_ratio(sum(s.recall for s in per_label), len(per_label)),
            f1=_ratio(sum(s.f1 for s in per_label), len(per_label)),
        ),
        exact_match_ratio=_ratio(exact_matches, len(gold)),
        mean_jaccard=_ratio(jaccard_sum, len(gold)),
    )


def candidate_recall(
    gold: Mapping[str, frozenset[str]], candidates: Mapping[str, frozenset[str]]
) -> float:
    """Share of gold codes that retrieval offered to the selector: the ceiling on final recall."""
    found = sum(
        len(codes & candidates.get(case_id, frozenset())) for case_id, codes in gold.items()
    )
    return _ratio(found, sum(len(codes) for codes in gold.values()))
