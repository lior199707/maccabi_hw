from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import bm25s

from app.constants import (
    FILE_ENCODING,
    LEXICAL_INDEX_CODES_FILE_NAME,
    LEXICAL_STOPWORDS_LANGUAGE,
)
from app.domain.models import IndexNotBuiltError, ScoredCode


class Bm25CodeIndex:
    """Sparse lexical (BM25) index over the same per-code text that is embedded."""

    def __init__(self, retriever: bm25s.BM25, codes: list[str]) -> None:
        self._retriever = retriever
        self._codes = codes

    @classmethod
    def build(cls, codes: Sequence[str], texts: Sequence[str]) -> Bm25CodeIndex:
        retriever = bm25s.BM25()
        retriever.index(_tokenize(list(texts)), show_progress=False)
        return cls(retriever, list(codes))

    @classmethod
    def load(cls, directory: Path) -> Bm25CodeIndex:
        codes_file = directory / LEXICAL_INDEX_CODES_FILE_NAME
        if not codes_file.is_file():
            raise IndexNotBuiltError(f"BM25 index not found at {directory}")
        codes = json.loads(codes_file.read_text(encoding=FILE_ENCODING))
        return cls(bm25s.BM25.load(str(directory)), codes)

    def save(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self._retriever.save(str(directory))
        (directory / LEXICAL_INDEX_CODES_FILE_NAME).write_text(
            json.dumps(self._codes), encoding=FILE_ENCODING
        )

    def search(self, query: str, limit: int) -> list[ScoredCode]:
        indices, scores = self._retriever.retrieve(
            _tokenize([query]), k=min(limit, len(self._codes)), show_progress=False
        )
        return [
            ScoredCode(code=self._codes[int(index)], score=float(score))
            for index, score in zip(indices[0], scores[0], strict=True)
            if score > 0
        ]


def _tokenize(texts: list[str]) -> Any:
    return bm25s.tokenize(texts, stopwords=LEXICAL_STOPWORDS_LANGUAGE, show_progress=False)
