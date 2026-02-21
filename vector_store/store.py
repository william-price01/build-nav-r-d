import json
import logging
import math
import re
from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np
from openai import OpenAI

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    text: str
    source: str
    chunk_index: int


class VectorStore:
    def __init__(self, client: OpenAI, embedding_model: str, embeddings: np.ndarray, chunks: List[Chunk]):
        self.client = client
        self.embedding_model = embedding_model
        self.embeddings = embeddings
        self.chunks = chunks
        self._idf_cache: Dict[str, float] = {}
        self._doc_tokens = [self._tokenize(c.text) for c in self.chunks]
        self._build_idf()

    @classmethod
    def load(cls, client: OpenAI, embedding_model: str, index_path: str, metadata_path: str) -> "VectorStore":
        with np.load(index_path) as data:
            embeddings = data["embeddings"]

        with open(metadata_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        chunks = [Chunk(**item) for item in metadata]
        logger.info("Loaded vector store: %d chunks", len(chunks))
        return cls(client, embedding_model, embeddings, chunks)

    def semantic_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        query_emb = self._embed_text(query)
        scores = self._cosine_similarity(query_emb, self.embeddings)
        top_indices = np.argsort(scores)[::-1][:top_k]

        return [
            {
                "text": self.chunks[i].text,
                "source": self.chunks[i].source,
                "score": float(scores[i]),
            }
            for i in top_indices
        ]

    def keyword_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        scores = []
        for idx, doc_tokens in enumerate(self._doc_tokens):
            tf = {}
            for token in doc_tokens:
                tf[token] = tf.get(token, 0) + 1

            doc_len = max(len(doc_tokens), 1)
            score = 0.0
            for token in query_tokens:
                token_tf = tf.get(token, 0) / doc_len
                score += token_tf * self._idf_cache.get(token, 0.0)
            scores.append((idx, score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return [
            {
                "text": self.chunks[idx].text,
                "source": self.chunks[idx].source,
                "score": float(score),
            }
            for idx, score in scores[:top_k]
        ]

    def hybrid_search(
        self,
        query: str,
        top_k: int = 5,
        semantic_weight: float = 0.7,
        keyword_weight: float = 0.3,
    ) -> List[Dict[str, Any]]:
        sem = self.semantic_search(query, top_k=max(top_k * 3, 10))
        kw = self.keyword_search(query, top_k=max(top_k * 3, 10))

        sem_map = {(r["source"], r["text"]): r["score"] for r in sem}
        kw_map = {(r["source"], r["text"]): r["score"] for r in kw}
        keys = set(sem_map) | set(kw_map)

        max_kw = max(kw_map.values()) if kw_map else 1.0
        if max_kw == 0:
            max_kw = 1.0

        merged = []
        for key in keys:
            sem_score = sem_map.get(key, 0.0)
            kw_score = kw_map.get(key, 0.0) / max_kw
            hybrid_score = semantic_weight * sem_score + keyword_weight * kw_score
            merged.append(
                {
                    "source": key[0],
                    "text": key[1],
                    "score": float(hybrid_score),
                    "semantic_score": float(sem_score),
                    "keyword_score": float(kw_score),
                }
            )

        merged.sort(key=lambda x: x["score"], reverse=True)
        return merged[:top_k]

    def _embed_text(self, text: str) -> np.ndarray:
        response = self.client.embeddings.create(model=self.embedding_model, input=text)
        vector = np.array(response.data[0].embedding, dtype=np.float32)
        return vector

    @staticmethod
    def _cosine_similarity(query_emb: np.ndarray, matrix: np.ndarray) -> np.ndarray:
        query_norm = np.linalg.norm(query_emb) + 1e-10
        mat_norm = np.linalg.norm(matrix, axis=1) + 1e-10
        return (matrix @ query_emb) / (mat_norm * query_norm)

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def _build_idf(self) -> None:
        n_docs = len(self._doc_tokens)
        df: Dict[str, int] = {}
        for tokens in self._doc_tokens:
            for token in set(tokens):
                df[token] = df.get(token, 0) + 1

        for token, freq in df.items():
            self._idf_cache[token] = math.log((n_docs + 1) / (freq + 1)) + 1.0
