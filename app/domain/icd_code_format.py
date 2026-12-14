from __future__ import annotations

import re

from app.constants import CATEGORY_LENGTH, CODE_SEPARATOR

_CODE_REFERENCE_PATTERN = re.compile(
    r"\b([A-Z][0-9][0-9A-Z](?:\.[0-9A-Z]{1,4})?)(?:-([A-Z][0-9][0-9A-Z]))?"
)


def undotted(code: str) -> str:
    return code.strip().upper().replace(CODE_SEPARATOR, "")


def normalize_code(raw: str) -> str:
    """Canonical dotted, upper-case form: 's52501a' -> 'S52.501A'."""
    compact = undotted(raw)
    if len(compact) <= CATEGORY_LENGTH:
        return compact
    return f"{compact[:CATEGORY_LENGTH]}{CODE_SEPARATOR}{compact[CATEGORY_LENGTH:]}"


def category_of(code: str) -> str:
    return undotted(code)[:CATEGORY_LENGTH]


def is_ancestor(ancestor: str, descendant: str) -> bool:
    ancestor_compact, descendant_compact = undotted(ancestor), undotted(descendant)
    return ancestor_compact != descendant_compact and descendant_compact.startswith(
        ancestor_compact
    )


def note_references_code(note: str, code: str) -> bool:
    """True when an instructional note such as 'migraine (G43.-)' or '(P35-P39)' covers `code`."""
    target = undotted(code)
    for start, range_end in _CODE_REFERENCE_PATTERN.findall(note):
        if range_end:
            if undotted(start)[:CATEGORY_LENGTH] <= target[:CATEGORY_LENGTH] <= range_end:
                return True
        elif target.startswith(undotted(start)):
            return True
    return False
