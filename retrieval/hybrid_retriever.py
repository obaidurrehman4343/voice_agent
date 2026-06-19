# retrieval/hybrid_retriever.py
"""
Hybrid Retrieval:
  1. BM25 keyword search
  2. Vector semantic search
  3. Merge + deduplicate
  4. Simple rerank by combined score
"""

import math
import re
from retrieval.chroma_client import ChromaClient
from retrieval.embeddings import Embedder

# ── BM25 ──────────────────────────────────────────────────────────────────────
STOP_WORDS = {"a","an","the","is","it","in","on","at","to","for","of",
              "and","or","are","was","were","do","does","did","can","i",
              "my","your","this","that","with","how","what","who","where",
              "when","why","be","have","has","had","not","but"}

def tokenize(text: str) -> list:
    tokens = re.findall(r'\b\w+\b', text.lower())
    return [t for t in tokens if t not in STOP_WORDS and len(t) > 1]

class BM25:
    def __init__(self, docs: list, k1=1.5, b=0.75):
        self.docs = docs
        self.k1   = k1
        self.b    = b
        self.N    = len(docs)
        self.tokenized = [tokenize(d) for d in docs]
        self.avgdl     = sum(len(t) for t in self.tokenized) / max(self.N, 1)
        self._build_idf()

    def _build_idf(self):
        self.idf = {}
        for tokens in self.tokenized:
            for t in set(tokens):
                self.idf[t] = self.idf.get(t, 0) + 1
        for t in self.idf:
            n = self.idf[t]
            self.idf[t] = math.log((self.N - n + 0.5) / (n + 0.5) + 1)

    def score(self, query: str) -> list:
        q_tokens = tokenize(query)
        scores   = []
        for i, tokens in enumerate(self.tokenized):
            dl    = len(tokens)
            sc    = 0.0
            tf_map = {}
            for t in tokens:
                tf_map[t] = tf_map.get(t, 0) + 1
            for t in q_tokens:
                if t not in self.idf:
                    continue
                tf   = tf_map.get(t, 0)
                idf  = self.idf[t]
                denom = tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                sc   += idf * (tf * (self.k1 + 1)) / denom
            scores.append((i, sc))
        return sorted(scores, key=lambda x: -x[1])


class HybridRetriever:
    def __init__(self, chroma: ChromaClient, all_docs: list):
        self.chroma   = chroma
        self.all_docs = all_docs   # list of str — all indexed documents
        self.bm25     = BM25(all_docs) if all_docs else None

    def retrieve(self, query: str, top_k: int = 3) -> list:
        results = {}

        # ── Vector search ────────────────────────────────────────────────────
        try:
            vec = self.chroma.query(query_text=query, n_results=top_k * 2)
            for doc, meta, dist in zip(
                vec["documents"][0],
                vec["metadatas"][0],
                vec["distances"][0]
            ):
                sim = max(0.0, 1.0 - dist)
                key = doc[:60]
                results[key] = {
                    "text":       doc,
                    "metadata":   meta,
                    "vec_score":  sim,
                    "bm25_score": 0.0
                }
        except Exception as e:
            print(f"  [hybrid] vector error: {e}")

        # ── BM25 search ──────────────────────────────────────────────────────
        if self.bm25 and self.all_docs:
            bm25_scores = self.bm25.score(query)
            max_score   = bm25_scores[0][1] if bm25_scores else 1.0
            for idx, sc in bm25_scores[:top_k * 2]:
                if max_score > 0:
                    norm_sc = sc / max_score
                else:
                    norm_sc = 0.0
                doc = self.all_docs[idx]
                key = doc[:60]
                if key in results:
                    results[key]["bm25_score"] = norm_sc
                else:
                    results[key] = {
                        "text":       doc,
                        "metadata":   {},
                        "vec_score":  0.0,
                        "bm25_score": norm_sc
                    }

        # ── Combine + rerank ─────────────────────────────────────────────────
        for key in results:
            v = results[key]["vec_score"]
            b = results[key]["bm25_score"]
            results[key]["final_score"] = 0.7 * v + 0.3 * b   # vector weighted more

        ranked = sorted(results.values(), key=lambda x: -x["final_score"])
        return ranked[:top_k]