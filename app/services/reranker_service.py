from __future__ import annotations

from collections.abc import Sequence

from sentence_transformers import CrossEncoder

from app.domain.models import ScoredCode


class CrossEncoderReranker:
    """Scores each (query, code text) pair jointly; slower but sharper than bi-encoder recall."""

    def __init__(self, model_name: str, device: str, max_tokens: int) -> None:
        self._model = CrossEncoder(model_name, device=device, max_length=max_tokens)

    def rerank(self, query: str, documents: Sequence[tuple[str, str]]) -> list[ScoredCode]:
        if not documents:
            return []
        scores = self._model.predict([(query, text) for _, text in documents])
        ranked = sorted(
            (
                ScoredCode(code=code, score=float(score))
                for (code, _), score in zip(documents, scores, strict=True)
            ),
            key=lambda scored: (-scored.score, scored.code),
        )
        return ranked
