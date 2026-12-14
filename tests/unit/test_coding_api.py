from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.coding_api import create_app
from app.constants import MAX_CASE_TEXT_CHARS
from app.domain.models import IndexNotBuiltError, LlmResponseError
from app.domain.visit_schemas import VisitPrediction
from tests.conftest import FIXTURES


def _make_container(tmp_path: Path) -> MagicMock:
    container = MagicMock()
    container.config.llm_model = "test-llm"
    container.config.embedding_model = "test-embedder"
    container.config.reranker_enabled = False
    container.config.review_score_threshold = 0.7
    container.config.test_share = 0.3
    container.config.visits_csv_path = FIXTURES / "visits_sample.csv"
    container.config.annotations_csv_path = FIXTURES / "annotations_sample.csv"
    container.config.evaluation_report_path = tmp_path / "evaluation_report.json"
    container.code_store.count.return_value = 6
    container.visit_pipeline.code_visit.side_effect = lambda visit_id, note: VisitPrediction(
        visit_id=visit_id, predictions=[], candidate_codes=["R51.9"]
    )
    return container


def test_health_reports_models_index_size_and_review_threshold(tmp_path: Path) -> None:
    response = TestClient(create_app(_make_container(tmp_path))).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "llm_model": "test-llm",
        "embedding_model": "test-embedder",
        "reranker_enabled": False,
        "indexed_codes": 6,
        "review_score_threshold": 0.7,
    }


def test_classify_returns_the_assignment_output_shape(tmp_path: Path) -> None:
    container = _make_container(tmp_path)

    response = TestClient(create_app(container)).post(
        "/api/classify", json={"visit_id": "V0123", "note_text": "כאב ראש"}
    )

    assert response.status_code == 200
    assert response.json()["visit_id"] == "V0123"
    assert response.json()["predictions"] == []
    container.visit_pipeline.code_visit.assert_called_once_with("V0123", "כאב ראש")


def test_classify_generates_a_visit_id_when_none_is_given(tmp_path: Path) -> None:
    response = TestClient(create_app(_make_container(tmp_path))).post(
        "/api/classify", json={"note_text": "כאב ראש"}
    )

    assert len(response.json()["visit_id"]) == 32


@pytest.mark.parametrize("text", ["", "x" * (MAX_CASE_TEXT_CHARS + 1)])
def test_classify_rejects_empty_and_oversized_notes(tmp_path: Path, text: str) -> None:
    container = _make_container(tmp_path)

    response = TestClient(create_app(container)).post("/api/classify", json={"note_text": text})

    assert response.status_code == 422
    container.visit_pipeline.code_visit.assert_not_called()


@pytest.mark.parametrize(
    ("error", "expected_status"),
    [
        (IndexNotBuiltError("index missing"), 503),
        (LlmResponseError("bad output"), 502),
        (httpx.ConnectError("refused"), 502),
    ],
)
def test_classify_maps_failures_to_status_codes(
    tmp_path: Path, error: Exception, expected_status: int
) -> None:
    container = _make_container(tmp_path)
    container.visit_pipeline.code_visit.side_effect = error

    response = TestClient(create_app(container)).post("/api/classify", json={"note_text": "case"})

    assert response.status_code == expected_status
    assert response.json()["detail"]


def test_visits_lists_unlabelled_visits_and_labelled_ones_with_physician_codes(
    tmp_path: Path,
) -> None:
    client = TestClient(create_app(_make_container(tmp_path)))

    unlabelled = client.get("/api/visits", params={"scope": "unlabelled"}).json()
    everything = client.get("/api/visits", params={"scope": "all", "limit": 2}).json()

    assert [visit["visit_id"] for visit in unlabelled] == ["V3"]
    assert unlabelled[0]["physician_codes"] == {}
    assert [visit["visit_id"] for visit in everything] == ["V1", "V2"]
    assert everything[0]["physician_codes"] == {"DR_A": ["R51.9", "S52.502A"], "DR_B": ["R51.9"]}


def test_evaluation_serves_the_saved_report_or_404(tmp_path: Path) -> None:
    container = _make_container(tmp_path)
    client = TestClient(create_app(container))

    assert client.get("/api/evaluation").status_code == 404

    container.config.evaluation_report_path.write_text(json.dumps({"visits": 160}), "utf-8")
    assert client.get("/api/evaluation").json() == {"visits": 160}
