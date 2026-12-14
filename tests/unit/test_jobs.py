from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from app.config.settings import AppConfig
from app.domain.icd_catalog import IcdCatalog
from app.domain.job_schemas import ClassifyScope, ExampleScope, JobName
from app.domain.models import CaseDataError, IcdDataError
from app.domain.visit_schemas import (
    CodePrediction,
    PredictionDetails,
    PredictionMethod,
    VisitPrediction,
)
from app.jobs.build_index import BuildIndexJob
from app.jobs.classify_visits import ClassifyVisitsJob
from app.jobs.evaluate_visits import EvaluateVisitsJob
from app.services.boilerplate_store import load_boilerplate, save_boilerplate
from app.services.catalog_store import load_catalog
from app.services.jsonl_reader import load_jsonl
from app.services.lexical_index import Bm25CodeIndex
from tests.conftest import CODES_FIXTURE, FIXTURES, INDEX_FIXTURE, TABULAR_FIXTURE


def _make_config(tmp_path: Path, **overrides: object) -> AppConfig:
    values: dict[str, object] = {
        "job_name": JobName.BUILD_INDEX,
        "icd_tabular_xml_path": TABULAR_FIXTURE,
        "icd_index_xml_paths": (INDEX_FIXTURE,),
        "icd_codes_file_path": CODES_FIXTURE,
        "index_dir": tmp_path / "index",
        "cases_path": tmp_path / "cases.jsonl",
        "predictions_path": tmp_path / "predictions.jsonl",
        "evaluation_report_path": tmp_path / "report.json",
        "visits_csv_path": FIXTURES / "visits_sample.csv",
        "annotations_csv_path": FIXTURES / "annotations_sample.csv",
    }
    return AppConfig(**{**values, **overrides})  # ty: ignore[invalid-argument-type]


def _make_container(config: AppConfig, catalog: IcdCatalog | None = None) -> MagicMock:
    container = MagicMock()
    container.config = config
    container.catalog = catalog
    container.embedder.dimension = 3
    container.embedder.embed.side_effect = lambda texts: [[0.0, 0.0, 1.0] for _ in texts]
    return container


def test_build_index_persists_catalog_bm25_and_vectors_for_billable_nodes(tmp_path: Path) -> None:
    config = _make_config(tmp_path)
    container = _make_container(config)
    events: list[str] = []
    container.code_store.recreate.side_effect = lambda dimension: events.append("recreate")
    upserted: list[str] = []

    def record_upsert(codes: Sequence[str], vectors: Sequence[object], offset: int) -> None:
        events.append("upsert")
        assert offset == len(upserted)
        upserted.extend(codes)

    container.code_store.upsert.side_effect = record_upsert

    BuildIndexJob().run(container)

    expected = ["G43.009", "G43.709", "R51.9", "S52.501", "S52.502", "S52.511", "T36.0"]
    assert upserted == expected
    assert events.index("recreate") < events.index("upsert")
    container.code_store.recreate.assert_called_once_with(3)
    assert len(load_catalog(config.index_dir / "catalog.jsonl")) == 18
    assert Bm25CodeIndex.load(config.index_dir / "bm25").search("headache", 1)[0].code == "R51.9"


def test_build_index_can_include_non_billable_nodes(tmp_path: Path) -> None:
    container = _make_container(_make_config(tmp_path, index_non_billable_codes=True))

    BuildIndexJob().run(container)

    indexed = [code for call in container.code_store.upsert.call_args_list for code in call.args[0]]
    assert "S52.5" in indexed and len(indexed) == 18


def test_build_index_fails_before_touching_the_vector_store_on_bad_source(tmp_path: Path) -> None:
    container = _make_container(_make_config(tmp_path, icd_tabular_xml_path=tmp_path / "no.xml"))

    with pytest.raises(IcdDataError):
        BuildIndexJob().run(container)

    container.code_store.recreate.assert_not_called()


def _prediction(visit_id: str, code: str, score: float, method: PredictionMethod) -> str:
    return VisitPrediction(
        visit_id=visit_id,
        predictions=[
            CodePrediction(
                code=code,
                score=score,
                evidence="e",
                description="d",
                method=method,
                needs_review=score < 0.7,
                details=PredictionDetails(problem_text="p"),
            )
        ],
        candidate_codes=[code],
    ).model_dump_json()


def test_build_index_builds_the_example_index_from_aligned_training_visits(
    tmp_path: Path,
) -> None:
    config = _make_config(tmp_path, test_share=0.99, boilerplate_min_share=0.6)
    container = _make_container(config)

    BuildIndexJob().run(container)

    scopes = [call.args[0] for call in container.example_store_for.call_args_list]
    rebuilds = container.example_store_for.return_value.rebuild.call_args_list
    assert scopes == [ExampleScope.TRAIN, ExampleScope.ALL]
    # With 99% of visits held out, the train-scope index has no precedents at all.
    assert rebuilds[0].args[0] == []
    examples, vectors, dimension = rebuilds[1].args
    # V1: DR_A listed both codes in problem order, so each problem gets its code.
    assert [(e.visit_id, e.code) for e in examples] == [
        ("V1", "R51.9"),
        ("V1", "S52.502A"),
        ("V2", "G43.009"),
    ]
    assert len(vectors) == 3 and dimension == 3
    assert load_boilerplate(config.index_dir / "boilerplate.json") == frozenset(
        {"ביקור מרפאתי. בת N", "סוכם על תוכנית טיפול"}
    )


def test_evaluate_visits_reports_scores_exposure_and_method_breakdowns(
    tmp_path: Path, catalog: IcdCatalog
) -> None:
    config = _make_config(tmp_path, test_share=0.99, boilerplate_min_share=0.6)
    save_boilerplate(
        frozenset({"ביקור מרפאתי. בת N", "סוכם על תוכנית טיפול"}),
        config.index_dir / "boilerplate.json",
    )
    config.predictions_path.write_text(
        _prediction("V1", "R51.9", 0.95, PredictionMethod.LABELLED_EXAMPLE)
        + "\n"
        + _prediction("V2", "G43.709", 0.33, PredictionMethod.LLM_SELECTION)
        + "\n",
        encoding="utf-8",
    )

    EvaluateVisitsJob().run(_make_container(config, catalog))

    report = json.loads(config.evaluation_report_path.read_text(encoding="utf-8"))
    # Gold: V1 {R51.9, S52.502A}, V2 {G43.009}. Predicted: V1 {R51.9}, V2 {G43.709}.
    assert report["visits"] == 2 and report["gold_codes"] == 3
    assert report["full_code"]["micro"]["precision"] == pytest.approx(1 / 2)
    assert report["full_code"]["micro"]["recall"] == pytest.approx(1 / 3)
    assert report["category"]["micro"]["recall"] == pytest.approx(2 / 3)
    assert report["precision_by_method"] == {
        "labelled_example": {"predictions": 1, "precision": 1.0},
        "llm_selection": {"predictions": 1, "precision": 0.0},
    }
    assert report["precision_by_review_flag"]["True"] == {"predictions": 1, "precision": 0.0}
    # With 99% of visits in the test split nothing is training data, so every code is unseen.
    assert report["recall_by_training_exposure"]["code_never_seen_in_training"]["gold_codes"] == 3
    assert report["physician_recall_of_union"] == {"DR_A": 1.0, "DR_B": pytest.approx(2 / 3)}


def test_evaluate_visits_rejects_predictions_for_unlabelled_visits(
    tmp_path: Path, catalog: IcdCatalog
) -> None:
    config = _make_config(tmp_path)
    config.predictions_path.write_text(
        _prediction("V3", "R51.9", 0.9, PredictionMethod.LLM_SELECTION) + "\n", encoding="utf-8"
    )

    with pytest.raises(CaseDataError, match="no annotations"):
        EvaluateVisitsJob().run(_make_container(config, catalog))


def test_classify_visits_writes_one_line_per_visit_in_scope(tmp_path: Path) -> None:
    config = _make_config(tmp_path, classify_scope=ClassifyScope.UNLABELLED)
    container = _make_container(config)
    container.visit_pipeline.code_visit.side_effect = lambda visit_id, note: VisitPrediction(
        visit_id=visit_id, predictions=[]
    )

    ClassifyVisitsJob().run(container)

    lines = config.predictions_path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["visit_id"] for line in lines] == ["V3"]


def test_load_jsonl_reports_the_offending_line(tmp_path: Path) -> None:
    path = tmp_path / "predictions.jsonl"
    path.write_text('{"visit_id": "V1", "predictions": []}\n{"visit_id": "V2"}\n', encoding="utf-8")

    with pytest.raises(CaseDataError, match=r"predictions\.jsonl:2"):
        load_jsonl(path, VisitPrediction)


def test_build_index_skips_when_manifest_matches_and_rebuilds_on_request(tmp_path: Path) -> None:
    config = _make_config(tmp_path)
    container = _make_container(config)
    BuildIndexJob().run(container)
    container.code_store.count.return_value = 7

    BuildIndexJob().run(container)
    assert container.code_store.recreate.call_count == 1

    BuildIndexJob().run(_make_container(_make_config(tmp_path, embedding_model="other/model")))
    forced = _make_container(_make_config(tmp_path, rebuild_index=True))
    forced.code_store.count.return_value = 7
    BuildIndexJob().run(forced)
    assert forced.code_store.recreate.call_count == 1
