from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import TYPE_CHECKING

from app.constants import BOILERPLATE_FILE_NAME
from app.domain.data_split import Split, split_of
from app.domain.job_schemas import ExampleScope
from app.domain.models import LabelledExample
from app.domain.visit_schemas import Visit
from app.domain.visit_segmentation import (
    align_codes_to_problems,
    find_boilerplate,
    segment_problems,
)
from app.services.boilerplate_store import save_boilerplate
from app.services.visit_repository import load_visits

if TYPE_CHECKING:
    from app.bootstrap import Container

logger = logging.getLogger(__name__)


def labelled_examples(
    visits: Sequence[Visit],
    boilerplate: frozenset[str],
    scope: ExampleScope,
    test_share: float,
) -> list[LabelledExample]:
    """(problem text, code) pairs from labelled visits whose codes align to their problems."""
    examples: list[LabelledExample] = []
    for visit in visits:
        if not visit.annotations:
            continue
        if scope is ExampleScope.TRAIN and split_of(visit.visit_id, test_share) is Split.TEST:
            continue
        aligned = align_codes_to_problems(
            segment_problems(visit.note_text, boilerplate), visit.annotations
        )
        examples.extend(
            LabelledExample(visit_id=visit.visit_id, text=text, code=code)
            for text, code in aligned or ()
        )
    return examples


def build_example_index(container: Container) -> None:
    """Boilerplate list and one vector index of physician-coded problems per scope."""
    config = container.config
    visits = load_visits(config.visits_csv_path, config.annotations_csv_path)
    boilerplate = find_boilerplate((v.note_text for v in visits), config.boilerplate_min_share)
    save_boilerplate(boilerplate, config.index_dir / BOILERPLATE_FILE_NAME)

    for scope in ExampleScope:
        examples = labelled_examples(visits, boilerplate, scope, config.test_share)
        vectors = container.embedder.embed([example.text for example in examples])
        container.example_store_for(scope).rebuild(examples, vectors, container.embedder.dimension)
        logger.info(
            "example index built",
            extra={"example_count": len(examples), "example_scope": scope},
        )
