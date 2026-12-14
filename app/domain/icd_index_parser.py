from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import defaultdict
from enum import StrEnum
from pathlib import Path

from app.constants import CODE_SEPARATOR, INDEX_CODE_TRUNCATION_MARK
from app.domain.models import IcdDataError


class IndexTag(StrEnum):
    MAIN_TERM = "mainTerm"
    TERM = "term"
    TITLE = "title"
    CODE = "code"


_PHRASE_SEPARATOR = ", "


def parse_index_synonyms(path: Path) -> dict[str, list[str]]:
    """Map each code to the clinician-facing phrases the Alphabetic Index files it under.

    A nested entry such as Headache > cluster > chronic becomes "Headache, cluster, chronic".
    Truncated references ("S52.5-") are attached to the code they point at ("S52.5").
    """
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        raise IcdDataError(f"cannot read ICD-10-CM index XML at {path}") from exc

    synonyms: dict[str, list[str]] = defaultdict(list)
    for main_term in root.iter(IndexTag.MAIN_TERM):
        _collect(main_term, (), synonyms)
    if not synonyms:
        raise IcdDataError(f"no coded index terms found in index XML at {path}")
    return dict(synonyms)


def _collect(term: ET.Element, parent_titles: tuple[str, ...], out: dict[str, list[str]]) -> None:
    title = term.find(IndexTag.TITLE)
    if title is None:
        raise IcdDataError(f"index <{term.tag}> without a <title>")
    title_text = " ".join(part.strip() for part in title.itertext() if part.strip())
    titles = (*parent_titles, title_text)

    code_text = (term.findtext(IndexTag.CODE) or "").strip()
    if code_text:
        out[code_text.rstrip(INDEX_CODE_TRUNCATION_MARK).rstrip(CODE_SEPARATOR)].append(
            _PHRASE_SEPARATOR.join(titles)
        )

    for child in term.findall(IndexTag.TERM):
        _collect(child, titles, out)
