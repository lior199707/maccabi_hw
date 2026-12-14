from __future__ import annotations

import json
from pathlib import Path

from app.constants import FILE_ENCODING
from app.domain.models import IndexNotBuiltError


def save_boilerplate(lines: frozenset[str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(lines), ensure_ascii=False), encoding=FILE_ENCODING)


def load_boilerplate(path: Path) -> frozenset[str]:
    if not path.is_file():
        raise IndexNotBuiltError(f"boilerplate list not found at {path}; run build_index first")
    return frozenset(json.loads(path.read_text(encoding=FILE_ENCODING)))
