from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import uvicorn

from app.api.coding_api import create_app

if TYPE_CHECKING:
    from app.bootstrap import Container

logger = logging.getLogger(__name__)


class ServeApiJob:
    """Long-running job: serves the coding pipeline over HTTP for the frontend."""

    def run(self, container: Container) -> None:
        config = container.config
        # Built before the socket opens: a missing index or model fails startup, not a request.
        pipeline = container.visit_pipeline
        logger.info(
            "pipeline ready",
            extra={"pipeline": type(pipeline).__name__, "llm_model": config.llm_model},
        )
        # log_config=None keeps the JSON root logger instead of uvicorn's own formatters.
        uvicorn.run(
            create_app(container), host=config.api_host, port=config.api_port, log_config=None
        )
