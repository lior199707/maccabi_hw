from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence

from app.domain.models import ScoredCode


def reciprocal_rank_fusion(rankings: Sequence[Sequence[str]], k: int) -> list[ScoredCode]:
    """Fuse ranked lists: score(d) = sum over lists of 1 / (k + rank(d)), rank starting at 1.

    Rank-based, so the incomparable score scales of dense cosine similarity and BM25 never mix.
    Ties are broken by code so the output is deterministic.
    """
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, code in enumerate(ranking, start=1):
            scores[code] += 1.0 / (k + rank)
    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    return [ScoredCode(code=code, score=score) for code, score in ordered]
