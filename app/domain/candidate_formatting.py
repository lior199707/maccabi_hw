from __future__ import annotations

from collections.abc import Sequence

from app.domain.models import IcdCode, SeventhCharacter

_SEVENTH_CHARACTER_PLACEHOLDER = "?"


def format_code_evidence(candidate: IcdCode) -> str:
    """The Tabular List citation shown to the reader for a selected code."""
    lineage = " > ".join((candidate.chapter, *candidate.ancestor_descriptions))
    return f"{candidate.code} {candidate.description} [{lineage}]"


def format_candidates(candidates: Sequence[IcdCode]) -> str:
    """Numbered candidate list, with each distinct 7th-character legend stated once."""
    legends = list(dict.fromkeys(c.seventh_characters for c in candidates if _needs_seventh(c)))
    blocks = [
        _format_candidate(position, candidate, legends)
        for position, candidate in enumerate(candidates, start=1)
    ]
    sections = ["Candidates:\n" + "\n\n".join(blocks)]
    if legends:
        sections.append(
            "\n".join(_format_legend(number, legend) for number, legend in enumerate(legends, 1))
        )
    return "\n\n".join(sections)


def _needs_seventh(candidate: IcdCode) -> bool:
    return bool(candidate.seventh_characters) and candidate.billable_codes != (candidate.code,)


def _format_legend(number: int, legend: Sequence[SeventhCharacter]) -> str:
    meanings = "; ".join(f"{option.char} = {option.meaning}" for option in legend)
    return f"7th character legend {number}: {meanings}"


def _format_candidate(
    position: int, candidate: IcdCode, legends: Sequence[Sequence[SeventhCharacter]]
) -> str:
    lines = [f"{position}. {candidate.code} - {candidate.description}"]
    if candidate.ancestor_descriptions:
        lines.append(f"   Category: {' > '.join(candidate.ancestor_descriptions)}")
    if candidate.inclusion_terms:
        lines.append(f"   Includes: {'; '.join(candidate.inclusion_terms)}")
    for label, notes in (
        ("Excludes1 (never code together)", candidate.excludes1),
        ("Code first", candidate.code_first),
        ("Use additional code", candidate.use_additional_code),
    ):
        if notes:
            lines.append(f"   {label}: {'; '.join(notes)}")
    if _needs_seventh(candidate) and candidate.billable_codes:
        # One pattern instead of up to 16 near-identical codes keeps injury prompts in context.
        stem = candidate.billable_codes[0][:-1]
        legend_number = legends.index(candidate.seventh_characters) + 1
        lines.append(
            f"   Reportable codes: {stem}{_SEVENTH_CHARACTER_PLACEHOLDER} where "
            f"{_SEVENTH_CHARACTER_PLACEHOLDER} is a 7th character from legend {legend_number}"
        )
    else:
        reportable = candidate.billable_codes or (candidate.code,)
        lines.append(f"   Reportable codes: {', '.join(reportable)}")
    return "\n".join(lines)
