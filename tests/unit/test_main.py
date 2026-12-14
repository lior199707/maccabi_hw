from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from app import main as main_module
from app.config.settings import AppConfig
from app.domain.job_schemas import JobName
from app.domain.models import DomainError


def _run_main(monkeypatch: pytest.MonkeyPatch, job_outcome: BaseException | None) -> MagicMock:
    monkeypatch.setenv("JOB_NAME", JobName.CLASSIFY_VISITS)
    container = MagicMock()
    job = MagicMock()
    job.run.side_effect = job_outcome
    monkeypatch.setattr(main_module, "build_container", lambda config: container)
    monkeypatch.setitem(main_module.JOB_REGISTRY, JobName.CLASSIFY_VISITS, lambda: job)
    with pytest.raises(SystemExit) as exit_info:
        main_module.main()
    container.exit_code = exit_info.value.code
    return container


def test_main_exits_0_on_success_and_shuts_down(monkeypatch: pytest.MonkeyPatch) -> None:
    container = _run_main(monkeypatch, None)

    assert container.exit_code == 0
    container.shutdown.assert_called_once()


def test_main_exits_1_on_domain_error(monkeypatch: pytest.MonkeyPatch) -> None:
    container = _run_main(monkeypatch, DomainError("index not built"))

    assert container.exit_code == 1
    container.shutdown.assert_called_once()


def test_main_exits_2_on_unexpected_error(monkeypatch: pytest.MonkeyPatch) -> None:
    container = _run_main(monkeypatch, RuntimeError("boom"))

    assert container.exit_code == 2
    container.shutdown.assert_called_once()


@pytest.mark.parametrize("job_name", [None, "not_a_job"])
def test_main_exits_1_on_invalid_job_name(
    monkeypatch: pytest.MonkeyPatch, job_name: str | None
) -> None:
    monkeypatch.delenv("JOB_NAME", raising=False)
    if job_name is not None:
        monkeypatch.setenv("JOB_NAME", job_name)

    with pytest.raises(SystemExit) as exit_info:
        main_module.main()

    assert exit_info.value.code == 1


def test_config_parses_env_and_is_frozen(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JOB_NAME", "build_index")
    monkeypatch.setenv("RERANKER_ENABLED", "false")
    monkeypatch.setenv("FINAL_TOP_K", "7")

    config = AppConfig()

    assert config.job_name is JobName.BUILD_INDEX
    assert config.reranker_enabled is False
    assert config.final_top_k == 7
    with pytest.raises(Exception, match="frozen"):
        config.final_top_k = 9  # ty: ignore[invalid-assignment]
