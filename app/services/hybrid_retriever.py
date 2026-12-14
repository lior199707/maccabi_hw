from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.icd_catalog import IcdCatalog, build_search_text
from app.domain.models import RetrievedCandidate, ScoredCode
from app.domain.pipeline_ports import DenseIndex, Embedder, LexicalIndex, Reranker
from app.domain.rank_fusion import reciprocal_rank_fusion


@dataclass(frozen=True)
class RetrievalParams:
    dense_top_k: int
    lexical_top_k: int
    rrf_k: int
    fused_top_k: int
    final_top_k: int
    default_expansion_limit: int
    sibling_expansion_top: int
    sibling_expansion_limit: int


class HybridRetriever:
    """Dense + BM25 retrieval fused with RRF, plus a cross-encoder view and default-code expansion.

    The reranker promotes some right codes and buries others, so its top-k is united with the
    fused top-k instead of replacing it.
    """

    def __init__(
        self,
        embedder: Embedder,
        dense_index: DenseIndex,
        lexical_index: LexicalIndex,
        reranker: Reranker | None,
        catalog: IcdCatalog,
        params: RetrievalParams,
    ) -> None:
        self._embedder = embedder
        self._dense_index = dense_index
        self._lexical_index = lexical_index
        self._reranker = reranker
        self._catalog = catalog
        self._params = params

    def retrieve(self, queries: Sequence[str]) -> list[RetrievedCandidate]:
        """Candidates for one condition described by one or more wordings (primary first).

        Every wording contributes a dense and a lexical ranking; all are fused together, and the
        cross-encoder runs once, against the primary wording.
        """
        params = self._params
        dense = [
            [hit.code for hit in self._dense_index.search(vector, params.dense_top_k)]
            for vector in self._embedder.embed(list(queries))
        ]
        lexical = [
            [hit.code for hit in self._lexical_index.search(query, params.lexical_top_k)]
            for query in queries
        ]
        fused = reciprocal_rank_fusion([*dense, *lexical], params.rrf_k)[: params.fused_top_k]
        ranked = fused[: params.final_top_k]

        if self._reranker is not None:
            documents = [
                (hit.code, build_search_text(self._catalog.node_for(hit.code))) for hit in fused
            ]
            reranked = self._reranker.rerank(queries[0], documents)[: params.final_top_k]
            seen = {hit.code for hit in reranked}
            ranked = reranked + [hit for hit in ranked if hit.code not in seen]

        codes = [hit.code for hit in ranked]
        ranked = ranked + self._sibling_expansion(codes)
        ranked = ranked + self._default_expansion([hit.code for hit in ranked])

        return [
            RetrievedCandidate(
                code=hit.code,
                score=hit.score,
                dense_rank=_best_rank(hit.code, dense),
                lexical_rank=_best_rank(hit.code, lexical),
            )
            for hit in ranked
        ]

    def _sibling_expansion(self, codes: list[str]) -> list[ScoredCode]:
        """Add the siblings of the leading candidates: retrieval usually finds the right
        subcategory before it finds the right leaf."""
        present = set(codes)
        added: list[ScoredCode] = []
        for code in codes[: self._params.sibling_expansion_top]:
            for sibling in self._catalog.siblings(code):
                if len(added) >= self._params.sibling_expansion_limit:
                    return added
                if sibling not in present:
                    present.add(sibling)
                    added.append(ScoredCode(code=sibling, score=0.0))
        return added

    def _default_expansion(self, codes: list[str]) -> list[ScoredCode]:
        """Round-robin over candidates so each contributes its nearest default code first."""
        limit = self._params.default_expansion_limit
        relatives = [self._catalog.default_relatives(code) for code in codes]
        present = set(codes)
        added: list[ScoredCode] = []
        for depth in range(max((len(r) for r in relatives), default=0)):
            for candidate_relatives in relatives:
                if len(added) >= limit:
                    return added
                if depth < len(candidate_relatives) and candidate_relatives[depth] not in present:
                    present.add(candidate_relatives[depth])
                    added.append(ScoredCode(code=candidate_relatives[depth], score=0.0))
        return added


def _best_rank(code: str, rankings: Sequence[Sequence[str]]) -> int | None:
    ranks = [ranking.index(code) + 1 for ranking in rankings if code in ranking]
    return min(ranks) if ranks else None
