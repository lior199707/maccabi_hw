from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ValidationError

from app.constants import FILE_ENCODING
from app.domain.models import CaseDataError


def load_jsonl[T: BaseModel](path: Path, model: type[T]) -> list[T]:
    if not path.is_file():
        raise CaseDataError(f"{model.__name__} file not found at {path}")
    records: list[T] = []
    with path.open(encoding=FILE_ENCODING) as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                records.append(model.model_validate_json(line))
            except ValidationError as exc:
                raise CaseDataError(
                    f"{path}:{line_number} is not a valid {model.__name__} "
                    f"({exc.error_count()} validation errors)"
                ) from exc
    if not records:
        raise CaseDataError(f"{path} contains no {model.__name__} records")
    return records
