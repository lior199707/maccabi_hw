from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any
from uuid import uuid4

import httpx
from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.constants import (
    API_CLASSIFY_PATH,
    API_EVALUATION_PATH,
    API_HEALTH_PATH,
    API_STATUS_OK,
    API_VISITS_PATH,
    APPLICATION_NAME,
    FILE_ENCODING,
    MAX_CASE_TEXT_CHARS,
    MAX_VISITS_PAGE,
)
from app.domain.data_split import split_of
from app.domain.job_schemas import ClassifyScope
from app.domain.models import DomainError, IndexNotBuiltError, LlmResponseError
from app.domain.visit_schemas import VisitPrediction
from app.jobs.classify_visits import in_scope
from app.services.visit_repository import load_visits

if TYPE_CHECKING:
    from app.bootstrap import Container

logger = logging.getLogger(__name__)


class ClassifyRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    visit_id: str | None = None
    note_text: str = Field(min_length=1, max_length=MAX_CASE_TEXT_CHARS)


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    llm_model: str
    embedding_model: str
    reranker_enabled: bool
    indexed_codes: int
    review_score_threshold: float


class VisitSample(BaseModel):
    """A visit from the assignment data, with the physicians' codes when it is labelled."""

    model_config = ConfigDict(extra="forbid")

    visit_id: str
    note_text: str
    split: str
    physician_codes: dict[str, list[str]]


_DOMAIN_ERROR_STATUS: dict[type[DomainError], int] = {
    IndexNotBuiltError: status.HTTP_503_SERVICE_UNAVAILABLE,
    LlmResponseError: status.HTTP_502_BAD_GATEWAY,
}


def create_app(container: Container) -> FastAPI:
    app = FastAPI(title=APPLICATION_NAME)
    config = container.config

    @app.get(API_HEALTH_PATH)
    def health() -> HealthResponse:
        return HealthResponse(
            status=API_STATUS_OK,
            llm_model=config.llm_model,
            embedding_model=config.embedding_model,
            reranker_enabled=config.reranker_enabled,
            indexed_codes=container.code_store.count(),
            review_score_threshold=config.review_score_threshold,
        )

    @app.post(API_CLASSIFY_PATH)
    def classify(request: ClassifyRequest) -> VisitPrediction:
        return container.visit_pipeline.code_visit(
            request.visit_id or uuid4().hex, request.note_text
        )

    @app.get(API_VISITS_PATH)
    def visits(
        scope: ClassifyScope = ClassifyScope.TEST,
        limit: int = Query(default=MAX_VISITS_PAGE, gt=0, le=MAX_VISITS_PAGE),
    ) -> list[VisitSample]:
        cases = load_visits(config.visits_csv_path, config.annotations_csv_path)
        return [
            VisitSample(
                visit_id=case.visit_id,
                note_text=case.note_text,
                split=split_of(case.visit_id, config.test_share),
                physician_codes=case.annotations,
            )
            for case in cases
            if in_scope(case, scope, config.test_share)
        ][:limit]

    @app.get(API_EVALUATION_PATH)
    def evaluation() -> dict[str, Any]:
        path = config.evaluation_report_path
        if not path.is_file():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="no evaluation report yet; run the evaluate_visits job",
            )
        return json.loads(path.read_text(encoding=FILE_ENCODING))

    @app.exception_handler(DomainError)
    def on_domain_error(request: Request, exc: DomainError) -> JSONResponse:
        logger.error(
            "request failed", extra={"path": request.url.path, "error_type": type(exc).__name__}
        )
        code = _DOMAIN_ERROR_STATUS.get(type(exc), status.HTTP_422_UNPROCESSABLE_CONTENT)
        return JSONResponse(status_code=code, content={"detail": str(exc)})

    @app.exception_handler(httpx.HTTPError)
    def on_upstream_error(request: Request, exc: httpx.HTTPError) -> JSONResponse:
        logger.error(
            "LLM backend unreachable",
            extra={"path": request.url.path, "error_type": type(exc).__name__},
        )
        return JSONResponse(
            status_code=status.HTTP_502_BAD_GATEWAY,
            content={"detail": f"LLM backend request failed ({type(exc).__name__})"},
        )

    return app
