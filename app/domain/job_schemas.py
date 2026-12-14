from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from app.bootstrap import Container


class JobName(StrEnum):
    BUILD_INDEX = "build_index"
    SERVE_API = "serve_api"
    CLASSIFY_VISITS = "classify_visits"
    EVALUATE_VISITS = "evaluate_visits"


class ExampleScope(StrEnum):
    """Which labelled visits feed the example index."""

    # Honest evaluation: the test split is never used as precedent.
    TRAIN = "train"
    # Final delivery: every labelled visit is precedent for new visits.
    ALL = "all"


class ClassifyScope(StrEnum):
    TEST = "test"
    UNLABELLED = "unlabelled"
    ALL = "all"


class Job(Protocol):
    def run(self, container: Container) -> None: ...
