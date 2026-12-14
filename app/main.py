from __future__ import annotations

import logging
import sys

from pydantic import ValidationError

from app.bootstrap import build_container
from app.config.settings import AppConfig
from app.constants import (
    APPLICATION_NAME,
    EXIT_DOMAIN_ERROR,
    EXIT_SUCCESS,
    EXIT_UNEXPECTED_ERROR,
)
from app.domain.models import DomainError
from app.jobs.registry import JOB_REGISTRY
from app.logging_config import configure_logging

logger = logging.getLogger(__name__)


def main() -> None:
    configure_logging(APPLICATION_NAME)
    try:
        config = AppConfig()
    except ValidationError as exc:
        invalid = sorted({str(error["loc"][0]).upper() for error in exc.errors()})
        logger.error("invalid configuration", extra={"invalid_env_vars": invalid})
        sys.exit(EXIT_DOMAIN_ERROR)

    logging.getLogger().setLevel(config.log_level)
    container = build_container(config)
    try:
        logger.info("job started", extra={"job_name": config.job_name})
        JOB_REGISTRY[config.job_name]().run(container)
        logger.info("job finished", extra={"job_name": config.job_name})
        exit_code = EXIT_SUCCESS
    except DomainError as exc:
        # DomainError messages are authored in this codebase and never embed case text.
        logger.error(
            "job failed",
            extra={
                "job_name": config.job_name,
                "error_type": type(exc).__name__,
                "error_detail": str(exc),
            },
        )
        exit_code = EXIT_DOMAIN_ERROR
    except Exception as exc:
        logger.exception(
            "job crashed", extra={"job_name": config.job_name, "error_type": type(exc).__name__}
        )
        exit_code = EXIT_UNEXPECTED_ERROR
    finally:
        container.shutdown()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
