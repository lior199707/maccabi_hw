from __future__ import annotations

import pytest

from app.domain.ground_truth import DisagreementKind, build_ground_truth
from app.domain.icd_catalog import IcdCatalog
from app.domain.multilabel_metrics import candidate_recall, score_multilabel


def test_ground_truth_is_the_union_when_annotators_only_omit(catalog: IcdCatalog) -> None:
    truth = build_ground_truth({"dr_a": ["R51.9"], "dr_b": ["r519", "S52.501A"]}, catalog)

    assert truth.codes == {"R51.9", "S52.501A"}
    assert truth.disagreements == ()
    assert not truth.has_contradiction
    assert truth.mean_pairwise_jaccard == pytest.approx(0.5)


def test_ground_truth_surfaces_excludes1_contradiction(catalog: IcdCatalog) -> None:
    truth = build_ground_truth({"dr_a": ["G43.009"], "dr_b": ["G43.709"]}, catalog)

    assert truth.has_contradiction
    (disagreement,) = truth.disagreements
    assert disagreement.kind is DisagreementKind.EXCLUDES1
    assert (disagreement.annotator_a, disagreement.code_a) == ("dr_a", "G43.009")


def test_ground_truth_keeps_most_specific_code_on_granularity_gap(catalog: IcdCatalog) -> None:
    truth = build_ground_truth({"dr_a": ["S52.5"], "dr_b": ["S52.501A"]}, catalog)

    assert truth.codes == {"S52.501A"}
    assert [d.kind for d in truth.disagreements] == [DisagreementKind.GRANULARITY]
    assert not truth.has_contradiction


def test_ground_truth_reports_unknown_codes(catalog: IcdCatalog) -> None:
    truth = build_ground_truth({"dr_a": ["Z99.99"]}, catalog)

    assert [d.kind for d in truth.disagreements] == [DisagreementKind.UNKNOWN_CODE]
    assert truth.mean_pairwise_jaccard is None


def test_multilabel_scores_match_hand_computation() -> None:
    gold = {"c1": frozenset({"A", "B"}), "c2": frozenset({"A"}), "c3": frozenset({"C"})}
    predicted = {"c1": frozenset({"A"}), "c2": frozenset({"A", "C"}), "c3": frozenset({"C"})}

    report = score_multilabel(gold, predicted)

    # TP=3 (A,A,C)  FP=1 (C in c2)  FN=1 (B in c1)
    assert report.micro.precision == pytest.approx(3 / 4)
    assert report.micro.recall == pytest.approx(3 / 4)
    assert report.micro.f1 == pytest.approx(3 / 4)
    # per label F1: A=1.0, B=0.0, C=2/3
    assert report.macro.f1 == pytest.approx((1.0 + 0.0 + 2 / 3) / 3)
    assert report.exact_match_ratio == pytest.approx(1 / 3)
    assert report.mean_jaccard == pytest.approx((1 / 2 + 1 / 2 + 1) / 3)


def test_multilabel_scores_reject_mismatched_cases() -> None:
    with pytest.raises(ValueError, match="different cases"):
        score_multilabel({"c1": frozenset({"A"})}, {"c2": frozenset({"A"})})


def test_candidate_recall_is_share_of_gold_codes_offered() -> None:
    gold = {"c1": frozenset({"A", "B"}), "c2": frozenset({"C"})}
    offered = {"c1": frozenset({"A", "X"}), "c2": frozenset({"C"})}

    assert candidate_recall(gold, offered) == pytest.approx(2 / 3)
