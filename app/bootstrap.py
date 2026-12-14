from __future__ import annotations

import logging
from functools import cached_property
from typing import TYPE_CHECKING

from app.config.settings import AppConfig
from app.constants import BOILERPLATE_FILE_NAME, CATALOG_FILE_NAME, LEXICAL_INDEX_DIR_NAME
from app.domain.icd_catalog import IcdCatalog
from app.domain.job_schemas import ExampleScope
from app.services.boilerplate_store import load_boilerplate
from app.services.catalog_store import load_catalog
from app.services.hybrid_retriever import HybridRetriever, RetrievalParams
from app.services.lexical_index import Bm25CodeIndex
from app.services.ollama_client import OllamaClient
from app.services.vector_store import QdrantCodeStore, QdrantExampleStore
from app.services.visit_coding_pipeline import VisitCodingParams, VisitCodingPipeline

if TYPE_CHECKING:
    from app.services.embedding_service import SentenceTransformerEmbedder
    from app.services.reranker_service import CrossEncoderReranker

logger = logging.getLogger(__name__)


class Container:
    """Wires every service from config. Services are built on first use so a job only pays for
    (and only requires the availability of) the models and stores it actually touches."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._example_stores: dict[ExampleScope, QdrantExampleStore] = {}

    @cached_property
    def catalog(self) -> IcdCatalog:
        return load_catalog(self.config.index_dir / CATALOG_FILE_NAME)

    @cached_property
    def embedder(self) -> SentenceTransformerEmbedder:
        # Imported on first use: loading torch costs seconds that model-free jobs should not pay.
        from app.services.embedding_service import SentenceTransformerEmbedder

        config = self.config
        return SentenceTransformerEmbedder(
            config.embedding_model,
            config.embedding_device,
            config.embedding_batch_size,
            config.embedding_max_tokens,
        )

    @cached_property
    def code_store(self) -> QdrantCodeStore:
        return QdrantCodeStore(self.config.qdrant_url, self.config.qdrant_collection)

    def example_store_for(self, scope: ExampleScope) -> QdrantExampleStore:
        """One collection per scope, so evaluation (train) and serving (all) never
        overwrite each other."""
        if scope not in self._example_stores:
            self._example_stores[scope] = QdrantExampleStore(
                self.config.qdrant_url, f"{self.config.example_collection}_{scope}"
            )
        return self._example_stores[scope]

    @cached_property
    def boilerplate(self) -> frozenset[str]:
        return load_boilerplate(self.config.index_dir / BOILERPLATE_FILE_NAME)

    @cached_property
    def visit_pipeline(self) -> VisitCodingPipeline:
        config = self.config
        return VisitCodingPipeline(
            self.llm,
            self.embedder,
            self.example_store_for(self.config.example_scope),
            self.retriever,
            self.catalog,
            self.boilerplate,
            VisitCodingParams(
                example_match_threshold=config.example_match_threshold,
                example_neighbours=config.example_neighbours,
                selection_votes=config.selection_votes,
                max_candidates=config.max_candidates,
                review_score_threshold=config.review_score_threshold,
            ),
        )

    @cached_property
    def lexical_index(self) -> Bm25CodeIndex:
        return Bm25CodeIndex.load(self.config.index_dir / LEXICAL_INDEX_DIR_NAME)

    @cached_property
    def reranker(self) -> CrossEncoderReranker | None:
        config = self.config
        if not config.reranker_enabled:
            return None
        from app.services.reranker_service import CrossEncoderReranker

        return CrossEncoderReranker(
            config.reranker_model, config.reranker_device, config.reranker_max_tokens
        )

    @cached_property
    def llm(self) -> OllamaClient:
        config = self.config
        return OllamaClient(
            config.ollama_url,
            config.llm_model,
            config.llm_temperature,
            config.llm_context_tokens,
            config.llm_timeout_seconds,
        )

    @cached_property
    def retriever(self) -> HybridRetriever:
        config = self.config
        return HybridRetriever(
            self.embedder,
            self.code_store,
            self.lexical_index,
            self.reranker,
            self.catalog,
            RetrievalParams(
                dense_top_k=config.dense_top_k,
                lexical_top_k=config.lexical_top_k,
                rrf_k=config.rrf_k,
                fused_top_k=config.fused_top_k,
                final_top_k=config.final_top_k,
                default_expansion_limit=config.default_expansion_limit,
                sibling_expansion_top=config.sibling_expansion_top,
                sibling_expansion_limit=config.sibling_expansion_limit,
            ),
        )

    def shutdown(self) -> None:
        for name in ("code_store", "llm"):
            service = self.__dict__.get(name)
            if service is not None:
                service.close()
        for store in self._example_stores.values():
            store.close()


def build_container(config: AppConfig) -> Container:
    return Container(config)
