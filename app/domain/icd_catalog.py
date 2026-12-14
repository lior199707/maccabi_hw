from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path

from app.constants import (
    FILE_ENCODING,
    FULL_CODE_LENGTH,
    PLACEHOLDER_CHARACTER,
    SEARCH_TEXT_CATEGORY_LABEL,
    SEARCH_TEXT_SYNONYMS_LABEL,
    SEVENTH_CHARACTER_STEM_LENGTH,
)
from app.domain.icd_code_format import (
    is_ancestor,
    normalize_code,
    note_references_code,
    undotted,
)
from app.domain.icd_tabular_parser import InheritedNote, TabularNode
from app.domain.models import IcdCode, IcdDataError

# ICD-10-CM's wording for the code to use when a distinguishing detail is not documented.
_DEFAULT_CODE_MARKER = re.compile(r"\bunspecified\b|without complication", re.IGNORECASE)


def read_billable_codes(codes_file: Path) -> frozenset[str]:
    """Undotted reportable codes: the first column of the CDC icd10cm-codes-<year>.txt file,
    which lists exactly the codes valid for reporting in that release."""
    try:
        lines = codes_file.read_text(encoding=FILE_ENCODING).splitlines()
    except OSError as exc:
        raise IcdDataError(f"cannot read ICD-10-CM codes file at {codes_file}") from exc
    billable = frozenset(line.split(maxsplit=1)[0] for line in lines if line.strip())
    if not billable:
        raise IcdDataError(f"no codes found in codes file at {codes_file}")
    return billable


def build_search_text(code: IcdCode) -> str:
    """Text that is embedded and lexically indexed for one code.

    Excludes / code-first notes are deliberately left out: they name *other* conditions and
    would pull this code towards queries about the conditions it excludes.
    """
    parts = [code.description]
    alternates = list(dict.fromkeys((*code.inclusion_terms, *code.index_synonyms)))
    if alternates:
        parts.append(f"{SEARCH_TEXT_SYNONYMS_LABEL}: {'; '.join(alternates)}")
    if code.ancestor_descriptions:
        parts.append(f"{SEARCH_TEXT_CATEGORY_LABEL}: {' > '.join(code.ancestor_descriptions)}")
    return ". ".join(parts)


class IcdCatalog:
    """In-memory lookup over Tabular List nodes and the billable codes they expand to."""

    def __init__(self, codes: Iterable[IcdCode]) -> None:
        self._by_code = {code.code: code for code in codes}
        self._node_by_billable = {
            billable: code for code in self._by_code.values() for billable in code.billable_codes
        }
        if not self._by_code:
            raise IcdDataError("ICD catalog is empty")
        self._children: dict[str, list[str]] = defaultdict(list)
        for code in self._by_code.values():
            if code.parent_code is not None:
                self._children[code.parent_code].append(code.code)

    def __len__(self) -> int:
        return len(self._by_code)

    def __iter__(self) -> Iterator[IcdCode]:
        return iter(self._by_code.values())

    def is_known(self, code: str) -> bool:
        return code in self._by_code or code in self._node_by_billable

    def is_billable(self, code: str) -> bool:
        return code in self._node_by_billable

    def node_for(self, code: str) -> IcdCode:
        """The Tabular node describing `code` (for 7th-character codes, their stem node)."""
        node = self._by_code.get(code) or self._node_by_billable.get(code)
        if node is None:
            raise IcdDataError(f"unknown ICD-10-CM code: {code!r}")
        return node

    def selectable_codes(self, node_code: str) -> tuple[str, ...]:
        """Codes a coder may report for a node: its billable expansions, else the node itself."""
        node = self.node_for(node_code)
        return node.billable_codes or (node.code,)

    def default_relatives(self, node_code: str) -> tuple[str, ...]:
        """Indexable "unspecified" / "without complications" nodes around a node, nearest first.

        Retrieval favours specific siblings because they share every query word; these are the
        codes a coder must fall back to when the text does not document the specific detail.
        """
        node = self.node_for(node_code)
        found: dict[str, None] = {}
        parent = node.parent_code
        while parent is not None:
            found.update(dict.fromkeys(self._default_descendants(parent)))
            parent = self._by_code[parent].parent_code
        found.pop(node.code, None)
        return tuple(found)

    def siblings(self, node_code: str) -> tuple[str, ...]:
        """Indexable nodes that share this node's parent."""
        node = self.node_for(node_code)
        if node.parent_code is None:
            return ()
        return tuple(
            child
            for child in self._children[node.parent_code]
            if child != node.code and self._by_code[child].is_billable_target
        )

    def _default_descendants(self, code: str) -> list[str]:
        defaults: list[str] = []
        for child_code in self._children.get(code, ()):
            child = self._by_code[child_code]
            if not _DEFAULT_CODE_MARKER.search(child.description):
                continue
            if child.is_billable_target:
                defaults.append(child_code)
            else:
                defaults.extend(self._default_descendants(child_code))
        return defaults

    def excludes1_conflict(self, code_a: str, code_b: str) -> bool:
        """True when an Excludes1 note says the two codes must never be reported together."""
        if code_a == code_b or is_ancestor(code_a, code_b) or is_ancestor(code_b, code_a):
            return False
        node_a, node_b = self.node_for(code_a), self.node_for(code_b)
        return any(note_references_code(note, code_b) for note in node_a.excludes1) or any(
            note_references_code(note, code_a) for note in node_b.excludes1
        )


def build_catalog(
    nodes: Iterable[TabularNode],
    index_synonyms: Mapping[str, list[str]],
    billable: frozenset[str],
    max_synonyms_per_code: int,
) -> IcdCatalog:
    expansions = _seventh_character_expansions(billable)
    return IcdCatalog(
        IcdCode(
            code=node.code,
            description=node.description,
            chapter=node.chapter,
            section=node.section,
            parent_code=node.parent_code,
            ancestor_descriptions=node.ancestor_descriptions,
            inclusion_terms=node.inclusion_terms,
            index_synonyms=tuple(dict.fromkeys(index_synonyms.get(node.code, ())))[
                :max_synonyms_per_code
            ],
            excludes1=node.notes[InheritedNote.EXCLUDES1],
            excludes2=node.notes[InheritedNote.EXCLUDES2],
            code_first=node.notes[InheritedNote.CODE_FIRST],
            use_additional_code=node.notes[InheritedNote.USE_ADDITIONAL_CODE],
            code_also=node.notes[InheritedNote.CODE_ALSO],
            seventh_characters=node.seventh_characters,
            billable_codes=_billable_codes(node, billable, expansions),
        )
        for node in nodes
    )


def _seventh_character_expansions(billable: frozenset[str]) -> dict[str, list[str]]:
    by_stem: dict[str, list[str]] = defaultdict(list)
    for code in sorted(billable):
        if len(code) == FULL_CODE_LENGTH:
            by_stem[code[:SEVENTH_CHARACTER_STEM_LENGTH]].append(code)
    return by_stem


def _billable_codes(
    node: TabularNode, billable: frozenset[str], expansions: Mapping[str, list[str]]
) -> tuple[str, ...]:
    compact = undotted(node.code)
    if compact in billable:
        return (node.code,)
    if node.has_children:
        return ()
    # Codes shorter than 6 characters are padded with the placeholder before the 7th character.
    stem = compact.ljust(SEVENTH_CHARACTER_STEM_LENGTH, PLACEHOLDER_CHARACTER)
    return tuple(normalize_code(code) for code in expansions.get(stem, ()))
