from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.candidate_formatting import format_candidates
from app.domain.models import IcdCode
from app.domain.visit_schemas import DiagnosisHypothesis

DIAGNOSIS_SYSTEM_PROMPT = """You are a physician who codes outpatient visits in ICD-10-CM. You \
receive ONE clinical problem taken from a Hebrew visit note: a complaint, supporting findings and \
sometimes the clinician's assessment.

State the single diagnosis that this documentation establishes, in English, worded the way \
ICD-10-CM titles it.
- When the note names the diagnosis or gives an assessment, use it.
- When it does not, infer the diagnosis from the complaint together with the findings \
(weakness after vomiting with potassium 2.9 -> hypokalemia; burning on urination with \
leukocytes in the urine -> acute cystitis; hand paresthesia with EMG showing median nerve \
compression -> carpal tunnel syndrome). A complaint plus a confirming finding is a diagnosis, \
not a symptom.
- Be exactly as specific as the documentation: include type, cause, acuity, anatomical site and \
side when they are written. Do not add details that are not written.
- Only when the findings do not establish any diagnosis, give the main symptom as the term.

You may also receive problems that physicians coded before. They show how findings map to a \
diagnosis and how specific the physicians are. They are usually about a DIFFERENT condition: \
learn the style, do not copy a diagnosis that does not fit this problem.

Fields:
- evidence_quote: the Hebrew span that best supports the diagnosis, copied verbatim.
- diagnosis_term: the diagnosis in English.
- alternative_terms: up to two other standard English names or wordings for the SAME diagnosis \
(synonyms, not different diagnoses).
- laterality: right, left, bilateral, unspecified (a paired body part with no side stated) or \
not_applicable."""

VISIT_SELECTION_SYSTEM_PROMPT = """You are a certified ICD-10-CM coder. You receive one clinical \
problem from a Hebrew visit note, the diagnosis a physician read from it, and a numbered list of \
candidate codes from the official ICD-10-CM Tabular List.

Choose the ONE candidate that codes this problem:
1. The code must describe the documented diagnosis. Every qualifier in the code description \
(complication, cause, type, site, side, acuity) must be supported by the problem text.
2. Among the candidates that satisfy rule 1, choose the most specific one. Use an "unspecified" \
code only for a detail the text really does not give.
3. Match the documented side; never choose the opposite side.
4. If a 7th character is required, take it from the legend: "initial encounter" for a new injury \
under active treatment unless the text says follow-up or sequela.
5. If no candidate describes the diagnosis, return an empty list.

Choose only from the listed reportable codes. reasoning: one sentence linking the text to the \
code description. confidence: 0 to 1."""


@dataclass(frozen=True)
class CodedPrecedent:
    """A problem a physician coded, shown to the LLM as a demonstration."""

    problem_text: str
    code: str
    description: str


def _format_precedents(precedents: Sequence[CodedPrecedent]) -> str:
    if not precedents:
        return ""
    shown = "\n".join(
        f"- Problem: {' / '.join(p.problem_text.splitlines())}\n"
        f"  Physicians coded: {p.code} {p.description}"
        for p in precedents
    )
    return f"Previously coded problems (for style, usually different conditions):\n{shown}\n\n"


def build_diagnosis_prompt(problem_text: str, precedents: Sequence[CodedPrecedent]) -> str:
    return (
        f"{_format_precedents(precedents)}"
        f"Clinical problem to diagnose:\n<problem>\n{problem_text}\n</problem>"
    )


def build_visit_selection_prompt(
    problem_text: str,
    hypothesis: DiagnosisHypothesis,
    candidates: Sequence[IcdCode],
    precedents: Sequence[CodedPrecedent],
) -> str:
    return (
        f"{_format_precedents(precedents)}"
        f"Clinical problem (Hebrew):\n<problem>\n{problem_text}\n</problem>\n"
        f"Diagnosis read from it: {hypothesis.diagnosis_term}\n"
        f"Laterality: {hypothesis.laterality}\n\n" + format_candidates(candidates)
    )
