"""
BM25 + reranker retrieval service.
Uses Chroma semantic candidates, then applies BM25 and a final reranker score.
"""

import logging
import math
import re
from collections import Counter
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class BM25RerankerService:
    def __init__(self):
        # BM25 hyperparameters
        self.k1 = 1.5
        self.b = 0.75
        logger.info("BM25RerankerService initialized")

    def _tokenize(self, text: str) -> List[str]:
        if not text:
            return []
        return re.findall(r"[a-zA-Z0-9_]+", text.lower())

    def _compute_bm25_scores(self, query: str, documents: List[str]) -> List[float]:
        query_terms = self._tokenize(query)
        if not query_terms or not documents:
            return [0.0 for _ in documents]

        tokenized_docs = [self._tokenize(doc) for doc in documents]
        doc_lens = [len(doc) for doc in tokenized_docs]
        avgdl = (sum(doc_lens) / len(doc_lens)) if doc_lens else 1.0

        term_doc_freq: Dict[str, int] = {}
        for term in set(query_terms):
            term_doc_freq[term] = sum(1 for doc in tokenized_docs if term in doc)

        n_docs = len(documents)
        scores: List[float] = []
        for doc_idx, terms in enumerate(tokenized_docs):
            score = 0.0
            tf = Counter(terms)
            dl = doc_lens[doc_idx] if doc_lens[doc_idx] > 0 else 1
            for term in query_terms:
                df = term_doc_freq.get(term, 0)
                if df == 0:
                    continue
                idf = math.log(1 + (n_docs - df + 0.5) / (df + 0.5))
                f = tf.get(term, 0)
                numerator = f * (self.k1 + 1)
                denominator = f + self.k1 * (1 - self.b + self.b * (dl / avgdl))
                score += idf * (numerator / denominator if denominator else 0.0)
            scores.append(score)
        return scores

    def _normalize(self, values: List[float]) -> List[float]:
        if not values:
            return []
        v_min = min(values)
        v_max = max(values)
        if v_max == v_min:
            return [0.0 for _ in values]
        return [(v - v_min) / (v_max - v_min) for v in values]

    def rerank(self, query: str, search_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not search_results.get("ids") or not search_results["ids"][0]:
            return []

        ids = search_results["ids"][0]
        docs = search_results["documents"][0]
        metadatas = search_results["metadatas"][0]
        distances = search_results["distances"][0]

        semantic_scores = [1.0 - d for d in distances]
        bm25_scores = self._compute_bm25_scores(query, docs)

        semantic_norm = self._normalize(semantic_scores)
        bm25_norm = self._normalize(bm25_scores)

        # Final reranker score: semantic + lexical blend
        # This replaces previous hybrid relevance/recency/popularity pipeline.
        reranker_scores = [
            0.65 * semantic_norm[i] + 0.35 * bm25_norm[i]
            for i in range(len(ids))
        ]

        results = []
        for i, case_id in enumerate(ids):
            results.append(
                {
                    "case_id": case_id,
                    "document": docs[i],
                    "metadata": metadatas[i],
                    "semantic_similarity": semantic_scores[i],
                    "bm25_score": bm25_scores[i],
                    "reranker_score": reranker_scores[i],
                    "rank": 0,
                }
            )

        results.sort(key=lambda x: x["reranker_score"], reverse=True)
        for i, item in enumerate(results):
            item["rank"] = i + 1
        return results


bm25_reranker_service = BM25RerankerService()

