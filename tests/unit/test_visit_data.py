from __future__ import annotations

from pathlib import Path

import pytest

from app.domain.data_split import Split, split_of
from app.domain.models import CaseDataError
from app.domain.visit_segmentation import (
    align_codes_to_problems,
    find_boilerplate,
    segment_problems,
)
from app.services.visit_repository import load_visits

NOTE = (
    "ביקור מרפאתי. בת 33.\n"
    "סיבת הפנייה: עלייה בטריגליצרידים.\n"
    "על פי המסמכים: טריגליצרידים 410.\n"
    "תלונה נוספת שנבדקה: הפרשות חלב.\n"
    "הממצא המחזק את התלונה הנוספת: פרולקטין מוגבר.\n"
    "סוכם על תוכנית טיפול ומעקב."
)
BOILERPLATE = frozenset({"ביקור מרפאתי. בת N", "סוכם על תוכנית טיפול ומעקב"})


def test_boilerplate_is_found_by_frequency_with_numbers_masked() -> None:
    notes = [NOTE, NOTE.replace("33", "61").replace("טריגליצרידים", "כולסטרול"), "שורה ייחודית"]

    found = find_boilerplate(notes, min_share=0.6)

    assert "ביקור מרפאתי. בת N" in found
    assert "סוכם על תוכנית טיפול ומעקב" in found
    assert "שורה ייחודית" not in found


def test_note_is_split_at_additional_problem_markers_without_boilerplate() -> None:
    problems = segment_problems(NOTE, BOILERPLATE)

    assert problems == [
        "סיבת הפנייה: עלייה בטריגליצרידים.\nעל פי המסמכים: טריגליצרידים 410.",
        "תלונה נוספת שנבדקה: הפרשות חלב.\nהממצא המחזק את התלונה הנוספת: פרולקטין מוגבר.",
    ]


def test_note_with_only_boilerplate_has_no_problems() -> None:
    assert segment_problems("ביקור מרפאתי. בת 20.\n", BOILERPLATE) == []


def test_codes_align_to_problems_in_recorded_order() -> None:
    aligned = align_codes_to_problems(
        ["p1", "p2"], {"DR_A": ["E78.1", "E22.1"], "DR_B": ["E78.1"], "DR_C": ["E78.1", "E22.1"]}
    )

    assert aligned == [("p1", "E78.1"), ("p2", "E22.1")]


@pytest.mark.parametrize(
    "annotations",
    [
        {"DR_A": ["E78.1"], "DR_B": ["E22.1"]},  # nobody listed the whole union
        {"DR_A": ["E78.1", "E22.1", "I10"]},  # more codes than problems
        {
            "DR_A": ["E78.1", "E22.1"],
            "DR_B": ["E22.1", "E78.1"],
        },  # complete lists disagree on order
    ],
)
def test_alignment_refuses_to_guess(annotations: dict[str, list[str]]) -> None:
    assert align_codes_to_problems(["p1", "p2"], annotations) is None


def test_split_is_deterministic_and_close_to_the_requested_share() -> None:
    ids = [f"V{i:04d}" for i in range(1, 601)]
    splits = [split_of(visit_id, 0.3) for visit_id in ids]

    assert splits == [split_of(visit_id, 0.3) for visit_id in ids]
    assert 0.25 < splits.count(Split.TEST) / len(ids) < 0.35


def test_load_visits_orders_codes_by_rank_and_normalises_them(tmp_path: Path) -> None:
    visits = tmp_path / "visits.csv"
    annotations = tmp_path / "annotations.csv"
    visits.write_text("visit_id,note_text\nV1,note one\nV2,note two\n", encoding="utf-8-sig")
    annotations.write_text(
        "visit_id,annotator_id,annotation_rank,icd10cm_code\nV1,DR_A,2,e221\nV1,DR_A,1,E78.1\n",
        encoding="utf-8",
    )

    first, second = load_visits(visits, annotations)

    assert first.annotations == {"DR_A": ["E78.1", "E22.1"]}
    assert second.annotations == {}


def test_load_visits_rejects_missing_columns(tmp_path: Path) -> None:
    visits = tmp_path / "visits.csv"
    annotations = tmp_path / "annotations.csv"
    visits.write_text("visit_id,text\nV1,note\n", encoding="utf-8")
    annotations.write_text(
        "visit_id,annotator_id,annotation_rank,icd10cm_code\nV1,DR_A,1,I10\n", encoding="utf-8"
    )

    with pytest.raises(CaseDataError, match="note_text"):
        load_visits(visits, annotations)
