from __future__ import annotations

import json
import logging
from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict
from typing import TYPE_CHECKING

from app.constants import BOILERPLATE_FILE_NAME, CALIBRATION_BINS, FILE_ENCODING
from app.domain.ground_truth import GroundTruth, build_ground_truth
from app.domain.icd_code_format import category_of
from app.domain.job_schemas import ExampleScope
from app.domain.models import CaseDataError
from app.domain.multilabel_metrics import candidate_recall, score_multilabel
from app.domain.score_calibration import calibration_report
from app.domain.visit_schemas import CodePrediction, PredictionMethod, Visit, VisitPrediction
from app.services.boilerplate_store import load_boilerplate
from app.services.example_indexing import labelled_examples
from app.services.jsonl_reader import load_jsonl
from app.services.visit_repository import load_visits

if TYPE_CHECKING:
    from app.bootstrap import Container

logger = logging.getLogger(__name__)

_SEEN = "code_has_training_example"
_UNSEEN = "code_never_seen_in_training"


def _ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def _categories(codes_by_visit: dict[str, frozenset[str]]) -> dict[str, frozenset[str]]:
    return {
        visit: frozenset(category_of(c) for c in codes) for visit, codes in codes_by_visit.items()
    }


def _precision_by(
    scored: Iterable[tuple[CodePrediction, bool]], key: str
) -> dict[str, dict[str, object]]:
    groups: dict[str, list[bool]] = {}
    for prediction, correct in scored:
        groups.setdefault(str(getattr(prediction, key)), []).append(correct)
    return {
        name: {"predictions": len(flags), "precision": _ratio(sum(flags), len(flags))}
        for name, flags in sorted(groups.items())
    }


def _annotator_reference(
    cases: dict[str, Visit], gold: dict[str, frozenset[str]]
) -> dict[str, float | None]:
    """Each physician scored against the union: the human recall the system is compared with."""
    found: Counter[str] = Counter()
    for visit_id, codes in gold.items():
        for annotator, assigned in cases[visit_id].annotations.items():
            found[annotator] += len(codes & frozenset(assigned))
    total = sum(len(codes) for codes in gold.values())
    return {annotator: _ratio(count, total) for annotator, count in sorted(found.items())}


class EvaluateVisitsJob:
    """Scores visit predictions against the audited union of the three physicians."""

    def run(self, container: Container) -> None:
        config = container.config
        all_cases = load_visits(config.visits_csv_path, config.annotations_csv_path)
        cases = {visit.visit_id: visit for visit in all_cases}
        predictions = {p.visit_id: p for p in load_jsonl(config.predictions_path, VisitPrediction)}
        unlabelled = sorted(v for v in predictions if not cases[v].annotations)
        if unlabelled:
            raise CaseDataError(f"{len(unlabelled)} predicted visits have no annotations")

        truths: dict[str, GroundTruth] = {
            visit_id: build_ground_truth(cases[visit_id].annotations, container.catalog)
            for visit_id in predictions
        }
        gold = {visit_id: truth.codes for visit_id, truth in truths.items()}
        predicted = {
            visit_id: frozenset(code.code for code in prediction.predictions)
            for visit_id, prediction in predictions.items()
        }
        scored = [
            (code, code.code in gold[visit_id])
            for visit_id, prediction in predictions.items()
            for code in prediction.predictions
        ]
        training_codes = {
            example.code
            for example in labelled_examples(
                all_cases,
                load_boilerplate(config.index_dir / BOILERPLATE_FILE_NAME),
                ExampleScope.TRAIN,
                config.test_share,
            )
        }
        recall_by_exposure: dict[str, list[bool]] = {_SEEN: [], _UNSEEN: []}
        for visit_id, codes in gold.items():
            for code in codes:
                exposure = _SEEN if code in training_codes else _UNSEEN
                recall_by_exposure[exposure].append(code in predicted[visit_id])

        report = {
            "visits": len(predictions),
            "gold_codes": sum(len(codes) for codes in gold.values()),
            "full_code": asdict(score_multilabel(gold, predicted)),
            "category": asdict(score_multilabel(_categories(gold), _categories(predicted))),
            "candidate_recall": candidate_recall(
                gold, {v: frozenset(p.candidate_codes) for v, p in predictions.items()}
            ),
            "recall_by_training_exposure": {
                name: {"gold_codes": len(hits), "recall": _ratio(sum(hits), len(hits))}
                for name, hits in recall_by_exposure.items()
            },
            "precision_by_method": _precision_by(scored, "method"),
            "precision_by_review_flag": _precision_by(scored, "needs_review"),
            "score_calibration": {
                method: asdict(
                    calibration_report(
                        [p.score for p, _ in scored if p.method is method],
                        [ok for p, ok in scored if p.method is method],
                        CALIBRATION_BINS,
                    )
                )
                for method in PredictionMethod
                if any(p.method is method for p, _ in scored)
            },
            "physician_recall_of_union": _annotator_reference(cases, gold),
            "ground_truth_audit": {
                "visits_with_contradiction": sorted(
                    visit_id for visit_id, truth in truths.items() if truth.has_contradiction
                ),
                "disagreements_by_kind": Counter(
                    d.kind for truth in truths.values() for d in truth.disagreements
                ),
            },
        }
        config.evaluation_report_path.parent.mkdir(parents=True, exist_ok=True)
        config.evaluation_report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False), encoding=FILE_ENCODING
        )
        logger.info(
            "visit evaluation saved",
            extra={
                "visit_count": len(predictions),
                "micro_f1": report["full_code"]["micro"]["f1"],
                "output_path": str(config.evaluation_report_path),
            },
        )
