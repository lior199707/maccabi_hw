from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from app.constants import FILE_ENCODING
from app.domain.icd_catalog import IcdCatalog
from app.domain.models import IcdCode, IndexNotBuiltError, SeventhCharacter

_SEVENTH_CHARACTERS_FIELD = "seventh_characters"


def save_catalog(catalog: IcdCatalog, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding=FILE_ENCODING) as handle:
        for code in catalog:
            handle.write(json.dumps(asdict(code), ensure_ascii=False) + "\n")


def load_catalog(path: Path) -> IcdCatalog:
    if not path.is_file():
        raise IndexNotBuiltError(f"ICD catalog not found at {path}; run the build_index job first")
    with path.open(encoding=FILE_ENCODING) as handle:
        return IcdCatalog(_from_record(json.loads(line)) for line in handle if line.strip())


def _from_record(record: dict[str, Any]) -> IcdCode:
    values: dict[str, Any] = {
        name: tuple(value) if isinstance(value, list) else value for name, value in record.items()
    }
    values[_SEVENTH_CHARACTERS_FIELD] = tuple(
        SeventhCharacter(**item) for item in record[_SEVENTH_CHARACTERS_FIELD]
    )
    return IcdCode(**values)
