from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace
from enum import StrEnum
from pathlib import Path

from app.domain.models import IcdDataError, SeventhCharacter


class TabularTag(StrEnum):
    CHAPTER = "chapter"
    SECTION = "section"
    DIAG = "diag"
    NAME = "name"
    DESC = "desc"
    NOTE = "note"
    INCLUSION_TERM = "inclusionTerm"
    SEVENTH_CHARACTER_DEF = "sevenChrDef"
    EXTENSION = "extension"


class InheritedNote(StrEnum):
    """Instructional notes that apply to a node and to every code beneath it."""

    EXCLUDES1 = "excludes1"
    EXCLUDES2 = "excludes2"
    CODE_FIRST = "codeFirst"
    USE_ADDITIONAL_CODE = "useAdditionalCode"
    CODE_ALSO = "codeAlso"


_EXTENSION_CHAR_ATTRIBUTE = "char"


@dataclass(frozen=True)
class TabularNode:
    code: str
    description: str
    chapter: str
    section: str
    parent_code: str | None
    ancestor_descriptions: tuple[str, ...]
    inclusion_terms: tuple[str, ...]
    notes: dict[InheritedNote, tuple[str, ...]]
    seventh_characters: tuple[SeventhCharacter, ...]
    has_children: bool


@dataclass(frozen=True)
class _Inherited:
    chapter: str
    section: str
    parent_code: str | None = None
    ancestor_descriptions: tuple[str, ...] = ()
    notes: dict[InheritedNote, tuple[str, ...]] = field(default_factory=dict)
    seventh_characters: tuple[SeventhCharacter, ...] = ()


def parse_tabular(path: Path) -> list[TabularNode]:
    """Flatten the Tabular List XML into nodes carrying their inherited context."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as exc:
        raise IcdDataError(f"cannot read ICD-10-CM tabular XML at {path}") from exc

    nodes: list[TabularNode] = []
    for chapter in root.iter(TabularTag.CHAPTER):
        chapter_title = _required_text(chapter, TabularTag.DESC)
        for section in chapter.findall(TabularTag.SECTION):
            context = _Inherited(
                chapter=chapter_title, section=_required_text(section, TabularTag.DESC)
            )
            for diag in section.findall(TabularTag.DIAG):
                _walk(diag, context, nodes)
    if not nodes:
        raise IcdDataError(f"no diagnosis nodes found in tabular XML at {path}")
    return nodes


def _walk(diag: ET.Element, inherited: _Inherited, out: list[TabularNode]) -> None:
    code = _required_text(diag, TabularTag.NAME)
    description = _required_text(diag, TabularTag.DESC)
    notes = {
        kind: inherited.notes.get(kind, ()) + _note_texts(diag, kind) for kind in InheritedNote
    }
    seventh_characters = _seventh_characters(diag) or inherited.seventh_characters
    children = diag.findall(TabularTag.DIAG)
    out.append(
        TabularNode(
            code=code,
            description=description,
            chapter=inherited.chapter,
            section=inherited.section,
            parent_code=inherited.parent_code,
            ancestor_descriptions=inherited.ancestor_descriptions,
            inclusion_terms=_note_texts(diag, TabularTag.INCLUSION_TERM),
            notes=notes,
            seventh_characters=seventh_characters,
            has_children=bool(children),
        )
    )
    child_context = replace(
        inherited,
        parent_code=code,
        ancestor_descriptions=(*inherited.ancestor_descriptions, description),
        notes=notes,
        seventh_characters=seventh_characters,
    )
    for child in children:
        _walk(child, child_context, out)


def _required_text(element: ET.Element, tag: str) -> str:
    text = element.findtext(tag)
    if text is None or not text.strip():
        raise IcdDataError(f"<{element.tag}> is missing a non-empty <{tag}>")
    return text.strip()


def _note_texts(diag: ET.Element, container_tag: str) -> tuple[str, ...]:
    return tuple(
        note.text.strip()
        for container in diag.findall(container_tag)
        for note in container.findall(TabularTag.NOTE)
        if note.text and note.text.strip()
    )


def _seventh_characters(diag: ET.Element) -> tuple[SeventhCharacter, ...]:
    return tuple(
        SeventhCharacter(
            char=extension.attrib[_EXTENSION_CHAR_ATTRIBUTE], meaning=(extension.text or "").strip()
        )
        for definition in diag.findall(TabularTag.SEVENTH_CHARACTER_DEF)
        for extension in definition.findall(TabularTag.EXTENSION)
    )
