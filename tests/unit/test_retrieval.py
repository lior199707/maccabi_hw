from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from app.domain.icd_catalog import IcdCatalog, build_search_text
from app.domain.models import IndexNotBuiltError, ScoredCode
from app.domain.rank_fusion import reciprocal_rank_fusion
from app.services.hybrid_retriever import HybridRetriever, RetrievalParams
from app.services.lexical_index import Bm25CodeIndex

PARAMS = RetrievalParams(
    dense_top_k=5,
    lexical_top_k=5,
    rrf_k=60,
    fused_top_k=5,
    final_top_k=2,
    default_expansion_limit=0,
    sibling_expansion_top=0,
    sibling_expansion_limit=0,
)


class _FakeEmbedder:
    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        return [[0.0] for _ in texts]


class _FakeDenseIndex:
    def __init__(self, codes: list[str]) -> None:
        self._codes = codes

    def search(self, vector: Sequence[float], limit: int) -> list[ScoredCode]:
        return [ScoredCode(code, 1.0) for code in self._codes[:limit]]


class _FakeLexicalIndex:
    def __init__(self, codes: list[str]) -> None:
        self._codes = codes

    def search(self, query: str, limit: int) -> list[ScoredCode]:
        return [ScoredCode(code, 1.0) for code in self._codes[:limit]]


class _ReversingReranker:
    def rerank(self, query: str, documents: Sequence[tuple[str, str]]) -> list[ScoredCode]:
        return [ScoredCode(code, float(i)) for i, (code, _) in enumerate(reversed(documents))]


def test_rrf_scores_follow_the_formula_and_reward_agreement() -> None:
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["b", "a", "d"]], k=60)

    scores = {hit.code: hit.score for hit in fused}
    assert scores["a"] == pytest.approx(1 / 61 + 1 / 62)
    assert scores["c"] == pytest.approx(1 / 63)
    # a and b tie on score; the tie is broken by code for determinism.
    assert [hit.code for hit in fused] == ["a", "b", "c", "d"]


def test_rrf_of_no_rankings_is_empty() -> None:
    assert reciprocal_rank_fusion([], k=60) == []


def test_bm25_index_ranks_lexical_match_first_and_round_trips(
    catalog: IcdCatalog, tmp_path: Path
) -> None:
    nodes = [node for node in catalog if node.is_billable_target]
    index = Bm25CodeIndex.build([n.code for n in nodes], [build_search_text(n) for n in nodes])
    index.save(tmp_path)

    hits = Bm25CodeIndex.load(tmp_path).search("fracture of left radius", limit=3)

    assert hits[0].code == "S52.502"
    assert all(hit.score > 0 for hit in hits)


def test_bm25_load_fails_when_index_missing(tmp_path: Path) -> None:
    with pytest.raises(IndexNotBuiltError):
        Bm25CodeIndex.load(tmp_path)


def test_hybrid_retriever_fuses_both_sources_and_records_ranks(catalog: IcdCatalog) -> None:
    retriever = HybridRetriever(
        _FakeEmbedder(),
        _FakeDenseIndex(["R51.9", "G43.009"]),
        _FakeLexicalIndex(["G43.009", "S52.501"]),
        None,
        catalog,
        PARAMS,
    )

    candidates = retriever.retrieve(["migraine"])

    assert [c.code for c in candidates] == ["G43.009", "R51.9"]
    assert (candidates[0].dense_rank, candidates[0].lexical_rank) == (2, 1)
    assert (candidates[1].dense_rank, candidates[1].lexical_rank) == (1, None)


def test_hybrid_retriever_applies_reranker_order(catalog: IcdCatalog) -> None:
    retriever = HybridRetriever(
        _FakeEmbedder(),
        _FakeDenseIndex(["R51.9", "G43.009"]),
        _FakeLexicalIndex(["G43.009", "S52.501"]),
        _ReversingReranker(),
        catalog,
        PARAMS,
    )

    # Fused order is G43.009, R51.9, S52.501. The reranker's top 2 (it reverses the order) come
    # first, then the fused top 2 that it did not already pick.
    assert [c.code for c in retriever.retrieve(["migraine"])] == ["S52.501", "R51.9", "G43.009"]


def test_hybrid_retriever_adds_unspecified_relatives_up_to_the_limit(catalog: IcdCatalog) -> None:
    params = RetrievalParams(
        dense_top_k=5,
        lexical_top_k=5,
        rrf_k=60,
        fused_top_k=5,
        final_top_k=1,
        default_expansion_limit=1,
        sibling_expansion_top=0,
        sibling_expansion_limit=0,
    )
    retriever = HybridRetriever(
        _FakeEmbedder(), _FakeDenseIndex(["S52.511"]), _FakeLexicalIndex([]), None, catalog, params
    )

    candidates = retriever.retrieve(["fracture of radial styloid, right"])

    assert [c.code for c in candidates] == ["S52.511", "S52.501"]
    assert candidates[1].dense_rank is None


def test_hybrid_retriever_fuses_every_wording_and_adds_siblings(catalog: IcdCatalog) -> None:
    params = RetrievalParams(
        dense_top_k=5,
        lexical_top_k=5,
        rrf_k=60,
        fused_top_k=5,
        final_top_k=2,
        default_expansion_limit=0,
        sibling_expansion_top=1,
        sibling_expansion_limit=5,
    )
    lexical = _FakeLexicalIndex(["S52.501"])
    retriever = HybridRetriever(
        _FakeEmbedder(), _FakeDenseIndex(["S52.501", "R51.9"]), lexical, None, catalog, params
    )

    candidates = retriever.retrieve(["distal radius fracture", "fracture of lower end of radius"])

    # Two wordings give four rankings; S52.501 leads all of them, and its sibling is appended.
    assert [c.code for c in candidates] == ["S52.501", "R51.9", "S52.502"]
    assert (candidates[0].dense_rank, candidates[0].lexical_rank) == (1, 1)
    assert candidates[2].dense_rank is None
