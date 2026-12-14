from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from app.constants import (
    ANNOTATION_ANNOTATOR_COLUMN,
    ANNOTATION_CODE_COLUMN,
    ANNOTATION_RANK_COLUMN,
    CSV_ENCODING,
    VISIT_ID_COLUMN,
    VISIT_NOTE_COLUMN,
)
from app.domain.icd_code_format import normalize_code
from app.domain.models import CaseDataError
from app.domain.visit_schemas import Visit


def _read_rows(path: Path, required: tuple[str, ...]) -> list[dict[str, str]]:
    try:
        with path.open(encoding=CSV_ENCODING, newline="") as handle:
            rows = list(csv.DictReader(handle))
    except OSError as exc:
        raise CaseDataError(f"cannot read {path}") from exc
    missing = [column for column in required if not rows or column not in rows[0]]
    if missing:
        raise CaseDataError(f"{path} is empty or lacks columns: {', '.join(missing)}")
    return rows


def load_visits(visits_csv: Path, annotations_csv: Path) -> list[Visit]:
    """Visits with each annotator's codes in the order the annotator recorded them."""
    annotation_rows = _read_rows(
        annotations_csv,
        (
            VISIT_ID_COLUMN,
            ANNOTATION_ANNOTATOR_COLUMN,
            ANNOTATION_RANK_COLUMN,
            ANNOTATION_CODE_COLUMN,
        ),
    )
    annotations: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for row in sorted(annotation_rows, key=lambda r: int(r[ANNOTATION_RANK_COLUMN])):
        annotations[row[VISIT_ID_COLUMN]][row[ANNOTATION_ANNOTATOR_COLUMN]].append(
            normalize_code(row[ANNOTATION_CODE_COLUMN])
        )
    return [
        Visit(
            visit_id=row[VISIT_ID_COLUMN],
            note_text=row[VISIT_NOTE_COLUMN],
            annotations=dict(annotations.get(row[VISIT_ID_COLUMN], {})),
        )
        for row in _read_rows(visits_csv, (VISIT_ID_COLUMN, VISIT_NOTE_COLUMN))
    ]
