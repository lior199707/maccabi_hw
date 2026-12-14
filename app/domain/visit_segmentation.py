from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence

# Phrases that open a further, separate problem inside one visit note.
ADDITIONAL_PROBLEM_MARKERS = (
    "בנוסף, נדונה בעיה נפרדת",
    "בסקירת מצב בריאותי נוסף עלה כי",
    "נושא נוסף שהועלה בביקור",
    "תלונה נוספת שנבדקה",
)
_DIGITS = re.compile(r"\d+")
_NUMBER_PLACEHOLDER = "N"
_WHITESPACE = re.compile(r"\s+")


def contains_quote(text: str, quote: str) -> bool:
    """Whether `quote` appears in `text`, ignoring case and whitespace differences."""

    def normalise(value: str) -> str:
        return _WHITESPACE.sub(" ", value).strip().casefold()

    return bool(quote.strip()) and normalise(quote) in normalise(text)


def _normalise_line(line: str) -> str:
    """Form used to recognise boilerplate: numbers masked so 'בת 30' and 'בת 61' are one line."""
    return _DIGITS.sub(_NUMBER_PLACEHOLDER, line.strip().rstrip("."))


def find_boilerplate(notes: Iterable[str], min_share: float) -> frozenset[str]:
    """Lines repeated across many notes (visit header, closing plan) carry no diagnosis."""
    note_list = list(notes)
    counts = Counter(
        line for note in note_list for line in {_normalise_line(raw) for raw in note.splitlines()}
    )
    threshold = min_share * len(note_list)
    return frozenset(line for line, count in counts.items() if line and count >= threshold)


def segment_problems(note_text: str, boilerplate: frozenset[str]) -> list[str]:
    """Split a note into one text block per clinical problem.

    A new block starts at an additional-problem marker; the lines after it (supporting findings,
    assessment) belong to that block. Boilerplate lines are dropped.
    """
    problems: list[list[str]] = []
    for raw in note_text.splitlines():
        line = raw.strip()
        if not line or _normalise_line(line) in boilerplate:
            continue
        if not problems or line.startswith(ADDITIONAL_PROBLEM_MARKERS):
            problems.append([])
        problems[-1].append(line)
    return ["\n".join(lines) for lines in problems]


def align_codes_to_problems(
    problems: Sequence[str], annotations: Mapping[str, Sequence[str]]
) -> list[tuple[str, str]] | None:
    """Pair each problem with one code, or None when the pairing would be a guess.

    Annotators record codes in the order the problems appear. The pairing is trusted only when
    one annotator listed every code in the union and the count equals the number of problems.
    """
    union = {code for codes in annotations.values() for code in codes}
    complete = [codes for codes in annotations.values() if set(codes) == union]
    if not complete or len(union) != len(problems) or len(complete[0]) != len(problems):
        return None
    if any(list(codes) != list(complete[0]) for codes in complete):
        return None
    return list(zip(problems, complete[0], strict=True))
