from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CalibrationReport:
    count: int
    brier_score: float
    expected_calibration_error: float
    mean_confidence_when_correct: float | None
    mean_confidence_when_wrong: float | None


def calibration_report(
    scores: Sequence[float], correct: Sequence[bool], bins: int
) -> CalibrationReport:
    """How far a stated score is from observed accuracy.

    Brier score is the mean squared error of the score as a probability. Expected calibration
    error groups predictions into equal-width score bins and averages |accuracy - score| weighted
    by bin size.
    """
    if not scores:
        raise ValueError("no predictions to assess")
    values = np.array(scores, dtype=float)
    labels = np.array(correct, dtype=float)
    bin_index = np.minimum((values * bins).astype(int), bins - 1)
    calibration_error = sum(
        float(np.sum(bin_index == b))
        / len(values)
        * abs(float(labels[bin_index == b].mean()) - float(values[bin_index == b].mean()))
        for b in range(bins)
        if np.any(bin_index == b)
    )
    right, wrong = values[labels == 1], values[labels == 0]
    return CalibrationReport(
        count=len(values),
        brier_score=float(np.mean((values - labels) ** 2)),
        expected_calibration_error=calibration_error,
        mean_confidence_when_correct=float(right.mean()) if len(right) else None,
        mean_confidence_when_wrong=float(wrong.mean()) if len(wrong) else None,
    )
