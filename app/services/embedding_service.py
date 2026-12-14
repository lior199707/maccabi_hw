from __future__ import annotations

from collections.abc import Sequence

from sentence_transformers import SentenceTransformer


class SentenceTransformerEmbedder:
    """Dense text encoder; vectors are L2-normalised so cosine similarity equals dot product."""

    def __init__(self, model_name: str, device: str, batch_size: int, max_tokens: int) -> None:
        self._model = SentenceTransformer(model_name, device=device)
        self._model.max_seq_length = max_tokens
        self._batch_size = batch_size

    @property
    def dimension(self) -> int:
        dimension = self._model.get_embedding_dimension()
        if dimension is None:
            raise RuntimeError("embedding model does not report its vector dimension")
        return dimension

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        vectors = self._model.encode(
            list(texts),
            batch_size=self._batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return vectors.tolist()
