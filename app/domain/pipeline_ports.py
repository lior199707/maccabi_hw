from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol

from pydantic import BaseModel

from app.domain.models import ScoredCode


class Embedder(Protocol):
    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class DenseIndex(Protocol):
    def search(self, vector: Sequence[float], limit: int) -> list[ScoredCode]: ...


class LexicalIndex(Protocol):
    def search(self, query: str, limit: int) -> list[ScoredCode]: ...


class Reranker(Protocol):
    def rerank(self, query: str, documents: Sequence[tuple[str, str]]) -> list[ScoredCode]: ...


class StructuredLlm(Protocol):
    def generate[T: BaseModel](
        self, system: str, user: str, response_model: type[T], schema: dict[str, Any] | None = None
    ) -> T: ...
