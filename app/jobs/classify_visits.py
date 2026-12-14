from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from app.constants import FILE_ENCODING
from app.domain.data_split import Split, split_of
from app.domain.job_schemas import ClassifyScope
from app.domain.visit_schemas import Visit
from app.services.visit_repository import load_visits

if TYPE_CHECKING:
    from app.bootstrap import Container

logger = logging.getLogger(__name__)


def in_scope(visit: Visit, scope: ClassifyScope, test_share: float) -> bool:
    if scope is ClassifyScope.ALL:
        return True
    if scope is ClassifyScope.UNLABELLED:
        return not visit.annotations
    return bool(visit.annotations) and split_of(visit.visit_id, test_share) is Split.TEST


class ClassifyVisitsJob:
    """Batch inference over the assignment visits; one JSON line per visit."""

    def run(self, container: Container) -> None:
        config = container.config
        visits = [
            visit
            for visit in load_visits(config.visits_csv_path, config.annotations_csv_path)
            if in_scope(visit, config.classify_scope, config.test_share)
        ]
        config.predictions_path.parent.mkdir(parents=True, exist_ok=True)
        # Written per visit so an interrupted run keeps what it has finished.
        with config.predictions_path.open("w", encoding=FILE_ENCODING) as handle:
            for visit in visits:
                prediction = container.visit_pipeline.code_visit(visit.visit_id, visit.note_text)
                handle.write(prediction.model_dump_json() + "\n")
                handle.flush()
        logger.info(
            "visit predictions saved",
            extra={
                "visit_count": len(visits),
                "classify_scope": config.classify_scope,
                "output_path": str(config.predictions_path),
            },
        )
