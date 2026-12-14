from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain.job_schemas import ClassifyScope, ExampleScope, JobName


class AppConfig(BaseSettings):
    """Read-only configuration, parsed once from environment variables at startup."""

    model_config = SettingsConfigDict(frozen=True, extra="ignore")

    job_name: JobName
    log_level: str = "INFO"

    # ICD-10-CM source files (read-only mount)
    icd_tabular_xml_path: Path = Path(
        "/data/icd10cm-table-and-index-2027/icd10cm-tabular_-2027.xml"
    )
    icd_index_xml_paths: tuple[Path, ...] = (
        Path("/data/icd10cm-table-and-index-2027/icd10cm-index-2027.xml"),
        Path("/data/icd10cm-table-and-index-2027/icd10cm-eindex-2027.xml"),
    )
    icd_codes_file_path: Path = Path("/data/icd10cm-code-descriptions-2027/icd10cm-codes-2027.txt")

    # Persisted artifacts (mounted volume): catalog + BM25 index
    index_dir: Path = Path("/artifacts/index")
    index_non_billable_codes: bool = False
    rebuild_index: bool = False
    max_index_synonyms_per_code: int = Field(default=25, ge=0)

    # Vector store
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "icd10cm_codes"

    # Embeddings / reranker (Hugging Face, cached on a mounted volume)
    embedding_model: str = "BAAI/bge-m3"
    embedding_device: str = "cpu"
    embedding_batch_size: int = Field(default=64, gt=0)
    embedding_max_tokens: int = Field(default=256, gt=0)
    reranker_enabled: bool = True
    reranker_device: str = "cpu"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    reranker_max_tokens: int = Field(default=256, gt=0)

    # Retrieval
    dense_top_k: int = Field(default=50, gt=0)
    lexical_top_k: int = Field(default=50, gt=0)
    rrf_k: int = Field(default=60, gt=0)
    fused_top_k: int = Field(default=40, gt=0)
    final_top_k: int = Field(default=8, gt=0)
    default_expansion_limit: int = Field(default=8, ge=0)
    sibling_expansion_top: int = Field(default=3, ge=0)
    sibling_expansion_limit: int = Field(default=12, ge=0)

    # LLM (Ollama)
    ollama_url: str = "http://ollama:11434"
    llm_model: str = "gemma3:12b"
    llm_temperature: float = Field(default=0.0, ge=0.0)
    llm_context_tokens: int = Field(default=8192, gt=0)
    llm_timeout_seconds: float = Field(default=600.0, gt=0)

    # Selection
    selection_votes: int = Field(default=3, ge=1)

    # HTTP API (serve_api job)
    api_host: str = "0.0.0.0"
    api_port: int = Field(default=8000, gt=0)

    # Assignment data and the labelled-example index
    visits_csv_path: Path = Path("/assignment_data/visits.csv")
    annotations_csv_path: Path = Path("/assignment_data/physician_annotations.csv")
    test_share: float = Field(default=0.3, gt=0.0, lt=1.0)
    boilerplate_min_share: float = Field(default=0.015, gt=0.0, lt=1.0)
    example_collection: str = "labelled_problems"
    example_scope: ExampleScope = ExampleScope.TRAIN
    example_match_threshold: float = Field(default=0.88, ge=0.0, le=1.0)
    example_neighbours: int = Field(default=3, gt=0)
    max_candidates: int = Field(default=40, gt=0)
    review_score_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    classify_scope: ClassifyScope = ClassifyScope.TEST

    # Job inputs / outputs
    predictions_path: Path = Path("/work/predictions.jsonl")
    evaluation_report_path: Path = Path("/work/evaluation_report.json")
