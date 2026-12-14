from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.icd_catalog import IcdCatalog, build_search_text
from app.domain.icd_code_format import (
    category_of,
    is_ancestor,
    normalize_code,
    note_references_code,
)
from app.domain.icd_index_parser import parse_index_synonyms
from app.domain.icd_tabular_parser import InheritedNote, parse_tabular
from app.domain.models import IcdDataError
from app.services.catalog_store import load_catalog, save_catalog
from tests.conftest import INDEX_FIXTURE, TABULAR_FIXTURE


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("s52501a", "S52.501A"), ("S52.501A", "S52.501A"), ("r51", "R51"), (" e119 ", "E11.9")],
)
def test_normalize_code(raw: str, expected: str) -> None:
    assert normalize_code(raw) == expected


def test_hierarchy_helpers() -> None:
    assert category_of("S52.501A") == "S52"
    assert is_ancestor("S52.5", "S52.501A")
    assert is_ancestor("T36.0X1", "T36.0X1A")
    assert not is_ancestor("S52.5", "S52.5")
    assert not is_ancestor("S52.6", "S52.501A")


@pytest.mark.parametrize(
    ("note", "code", "expected"),
    [
        ("chronic migraine without aura (G43.7-)", "G43.709", True),
        ("chronic migraine without aura (G43.7-)", "G43.009", False),
        ("traumatic amputation of forearm (S58.-)", "S58.011A", True),
        ("infections specific to the perinatal period (P35-P39)", "P37.1", True),
        ("infections specific to the perinatal period (P35-P39)", "P40.0", False),
        ("headache NOS (R51.9)", "R51.9", True),
        ("note without any code", "R51.9", False),
    ],
)
def test_note_references_code(note: str, code: str, expected: bool) -> None:
    assert note_references_code(note, code) is expected


def test_tabular_nodes_inherit_notes_and_seventh_characters() -> None:
    nodes = {node.code: node for node in parse_tabular(TABULAR_FIXTURE)}

    leaf = nodes["G43.009"]
    assert leaf.parent_code == "G43.00"
    assert leaf.ancestor_descriptions == (
        "Migraine",
        "Migraine without aura",
        "Migraine without aura, not intractable",
    )
    assert leaf.notes[InheritedNote.EXCLUDES1] == (
        "headache NOS (R51.9)",
        "chronic migraine without aura (G43.7-)",
    )
    assert nodes["G43.709"].notes[InheritedNote.EXCLUDES1] == ("headache NOS (R51.9)",)
    assert nodes["G43.0"].inclusion_terms == ("Common migraine",)
    assert [c.char for c in nodes["S52.501"].seventh_characters] == ["A", "D"]
    assert nodes["S52.50"].has_children and not nodes["S52.501"].has_children


def test_tabular_parser_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(IcdDataError):
        parse_tabular(tmp_path / "absent.xml")


def test_index_synonyms_join_nested_titles_and_resolve_truncated_codes() -> None:
    synonyms = parse_index_synonyms(INDEX_FIXTURE)

    assert synonyms["R51.9"] == ["Headache", "Headache, chronic daily"]
    assert synonyms["G43.7"] == ["Headache, migraine (type), chronic"]
    assert synonyms["G43"] == ["Hemicrania"]


def test_catalog_expands_billable_codes(catalog: IcdCatalog) -> None:
    assert catalog.node_for("R51.9").billable_codes == ("R51.9",)
    assert catalog.node_for("S52.501").billable_codes == ("S52.501A", "S52.501D")
    # Short stems are padded with the X placeholder before the 7th character.
    assert catalog.node_for("T36.0").billable_codes == ("T36.0XXA",)
    assert catalog.node_for("S52.5").billable_codes == ()
    assert catalog.node_for("S52.501A").code == "S52.501"
    assert catalog.is_billable("S52.501A") and not catalog.is_billable("S52.501")
    assert catalog.selectable_codes("S52.5") == ("S52.5",)
    assert not catalog.is_known("Z99.99")
    with pytest.raises(IcdDataError):
        catalog.node_for("Z99.99")


def test_excludes1_conflict_uses_inherited_notes(catalog: IcdCatalog) -> None:
    assert catalog.excludes1_conflict("G43.009", "G43.709")
    assert catalog.excludes1_conflict("R51.9", "G43.709")
    assert not catalog.excludes1_conflict("R51.9", "S52.501A")
    assert not catalog.excludes1_conflict("G43.0", "G43.009")


def test_search_text_has_synonyms_and_lineage_but_no_excludes_notes(catalog: IcdCatalog) -> None:
    text = build_search_text(catalog.node_for("R51.9"))

    assert text.startswith("Headache, unspecified")
    assert "Facial pain NOS" in text and "Headache, chronic daily" in text
    assert "Category: Headache" in text
    assert "R51.9" not in build_search_text(catalog.node_for("G43.009"))


def test_catalog_round_trips_through_disk(catalog: IcdCatalog, tmp_path: Path) -> None:
    path = tmp_path / "catalog.jsonl"
    save_catalog(catalog, path)

    assert list(load_catalog(path)) == list(catalog)


def test_default_relatives_are_the_nearby_unspecified_codes(catalog: IcdCatalog) -> None:
    assert catalog.default_relatives("S52.511") == ("S52.501", "S52.502")
    assert catalog.default_relatives("S52.501") == ("S52.502",)
    assert catalog.default_relatives("G43.009") == ()
