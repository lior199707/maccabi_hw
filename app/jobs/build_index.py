from __future__ import annotations

import json
import logging
from collections import defaultdict
from itertools import batched
from pathlib import Path
from typing import TYPE_CHECKING

from app.constants import (
    CATALOG_FILE_NAME,
    FILE_ENCODING,
    INDEX_MANIFEST_FILE_NAME,
    LEXICAL_INDEX_DIR_NAME,
    VECTOR_UPSERT_BATCH_SIZE,
)
from app.domain.icd_catalog import build_catalog, build_search_text, read_billable_codes
from app.domain.icd_index_parser import parse_index_synonyms
from app.domain.icd_tabular_parser import parse_tabular
from app.services.catalog_store import save_catalog
from app.services.example_indexing import build_example_index
from app.services.lexical_index import Bm25CodeIndex

if TYPE_CHECKING:
    from app.bootstrap import Container

logger = logging.getLogger(__name__)


class BuildIndexJob:
    """Ingestion: ICD-10-CM files -> catalog, vectors, BM25; labelled visits -> example index."""

    def run(self, container: Container) -> None:
        config = container.config
        manifest_path = config.index_dir / INDEX_MANIFEST_FILE_NAME
        settings: dict[str, object] = {
            "embedding_model": config.embedding_model,
            "embedding_max_tokens": config.embedding_max_tokens,
            "index_non_billable_codes": config.index_non_billable_codes,
            "max_index_synonyms_per_code": config.max_index_synonyms_per_code,
        }
        if not config.rebuild_index and _is_current(manifest_path, settings, container):
            logger.info("code index already built for these settings; skipping")
        else:
            self._build_code_index(container, manifest_path, settings)
        # Cheap (hundreds of short texts) and depends on EXAMPLE_SCOPE, so it is always rebuilt.
        build_example_index(container)

    def _build_code_index(
        self, container: Container, manifest_path: Path, settings: dict[str, object]
    ) -> None:
        config = container.config
        manifest_path.unlink(missing_ok=True)

        synonyms: dict[str, list[str]] = defaultdict(list)
        for index_path in config.icd_index_xml_paths:
            for code, phrases in parse_index_synonyms(index_path).items():
                synonyms[code].extend(phrases)

        catalog = build_catalog(
            parse_tabular(config.icd_tabular_xml_path),
            synonyms,
            read_billable_codes(config.icd_codes_file_path),
            config.max_index_synonyms_per_code,
        )
        save_catalog(catalog, config.index_dir / CATALOG_FILE_NAME)

        indexed = [
            code for code in catalog if config.index_non_billable_codes or code.is_billable_target
        ]
        codes = [code.code for code in indexed]
        texts = [build_search_text(code) for code in indexed]
        logger.info(
            "catalog built", extra={"catalog_size": len(catalog), "indexed_count": len(indexed)}
        )

        Bm25CodeIndex.build(codes, texts).save(config.index_dir / LEXICAL_INDEX_DIR_NAME)
        logger.info("lexical index saved", extra={"indexed_count": len(indexed)})

        container.code_store.recreate(container.embedder.dimension)
        offset = 0
        for batch in batched(zip(codes, texts, strict=True), VECTOR_UPSERT_BATCH_SIZE):
            batch_codes = [code for code, _ in batch]
            vectors = container.embedder.embed([text for _, text in batch])
            container.code_store.upsert(batch_codes, vectors, offset)
            offset += len(batch)
            logger.info("vectors upserted", extra={"upserted": offset, "total": len(indexed)})

        # Written last: its presence means every artifact above is complete.
        manifest_path.write_text(
            json.dumps({**settings, "indexed_count": len(indexed)}), encoding=FILE_ENCODING
        )


def _is_current(manifest_path: Path, settings: dict[str, object], container: Container) -> bool:
    if not manifest_path.is_file():
        return False
    manifest = json.loads(manifest_path.read_text(encoding=FILE_ENCODING))
    indexed_count = manifest.pop("indexed_count", None)
    return manifest == settings and container.code_store.count() == indexed_count
