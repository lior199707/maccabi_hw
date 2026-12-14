from __future__ import annotations

import logging
from collections.abc import Sequence
from itertools import batched

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.constants import (
    VECTOR_PAYLOAD_CODE_KEY,
    VECTOR_PAYLOAD_TEXT_KEY,
    VECTOR_PAYLOAD_VISIT_KEY,
    VECTOR_UPSERT_BATCH_SIZE,
)
from app.domain.models import ExampleMatch, IndexNotBuiltError, LabelledExample, ScoredCode

logger = logging.getLogger(__name__)


class QdrantCodeStore:
    """Dense vectors for ICD codes. The payload holds only the code; details live in the catalog."""

    def __init__(self, url: str, collection: str) -> None:
        self._client = QdrantClient(url=url)
        self._collection = collection

    def recreate(self, dimension: int) -> None:
        if self._client.collection_exists(self._collection):
            self._client.delete_collection(self._collection)
        self._client.create_collection(
            self._collection,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
        )
        logger.info(
            "vector collection created",
            extra={"collection": self._collection, "dimension": dimension},
        )

    def upsert(self, codes: Sequence[str], vectors: Sequence[Sequence[float]], offset: int) -> None:
        points = [
            PointStruct(id=offset + i, vector=list(vector), payload={VECTOR_PAYLOAD_CODE_KEY: code})
            for i, (code, vector) in enumerate(zip(codes, vectors, strict=True))
        ]
        for batch in batched(points, VECTOR_UPSERT_BATCH_SIZE):
            self._client.upsert(self._collection, points=list(batch))

    def search(self, vector: Sequence[float], limit: int) -> list[ScoredCode]:
        if not self._client.collection_exists(self._collection):
            raise IndexNotBuiltError(f"vector collection {self._collection!r} does not exist")
        response = self._client.query_points(
            self._collection, query=list(vector), limit=limit, with_payload=True
        )
        return [
            ScoredCode(code=(point.payload or {})[VECTOR_PAYLOAD_CODE_KEY], score=point.score)
            for point in response.points
        ]

    def count(self) -> int:
        if not self._client.collection_exists(self._collection):
            return 0
        return self._client.count(self._collection, exact=True).count

    def close(self) -> None:
        self._client.close()


class QdrantExampleStore:
    """Dense vectors of physician-coded problems, searched for precedents of a new problem."""

    def __init__(self, url: str, collection: str) -> None:
        self._client = QdrantClient(url=url)
        self._collection = collection

    def rebuild(
        self,
        examples: Sequence[LabelledExample],
        vectors: Sequence[Sequence[float]],
        dimension: int,
    ) -> None:
        if self._client.collection_exists(self._collection):
            self._client.delete_collection(self._collection)
        self._client.create_collection(
            self._collection,
            vectors_config=VectorParams(size=dimension, distance=Distance.COSINE),
        )
        points = [
            PointStruct(
                id=position,
                vector=list(vector),
                payload={
                    VECTOR_PAYLOAD_CODE_KEY: example.code,
                    VECTOR_PAYLOAD_VISIT_KEY: example.visit_id,
                    VECTOR_PAYLOAD_TEXT_KEY: example.text,
                },
            )
            for position, (example, vector) in enumerate(zip(examples, vectors, strict=True))
        ]
        for batch in batched(points, VECTOR_UPSERT_BATCH_SIZE):
            self._client.upsert(self._collection, points=list(batch))

    def search(self, vector: Sequence[float], limit: int) -> list[ExampleMatch]:
        if not self._client.collection_exists(self._collection):
            raise IndexNotBuiltError(f"example collection {self._collection!r} does not exist")
        response = self._client.query_points(
            self._collection, query=list(vector), limit=limit, with_payload=True
        )
        return [
            ExampleMatch(
                example=LabelledExample(
                    visit_id=(point.payload or {})[VECTOR_PAYLOAD_VISIT_KEY],
                    text=(point.payload or {})[VECTOR_PAYLOAD_TEXT_KEY],
                    code=(point.payload or {})[VECTOR_PAYLOAD_CODE_KEY],
                ),
                similarity=point.score,
            )
            for point in response.points
        ]

    def close(self) -> None:
        self._client.close()
