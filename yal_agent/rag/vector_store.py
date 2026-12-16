
from typing import Any

import numpy as np


class VectorStore:
    """Stores embeddings and retrieves semantically similar text chunks."""

    def __init__(self):
        self.embeddings: np.ndarray | None = None
        self.chunks: list[dict[str, Any]] = []

    def add_documents(
        self,
        chunks: list[dict[str, Any]],
        embeddings: np.ndarray,
    ) -> None:
        """Store document chunks and their corresponding embeddings."""

        if len(chunks) != len(embeddings):
            raise ValueError(
                "Number of chunks must match number of embeddings"
            )

        if embeddings.ndim != 2:
            raise ValueError("Embeddings must be a two-dimensional array")

        if self.embeddings is not None:
            if embeddings.shape[1] != self.embeddings.shape[1]:
                raise ValueError("Embedding dimensions do not match")

            self.embeddings = np.vstack([self.embeddings, embeddings])
            self.chunks.extend(chunks)
        else:
            self.embeddings = np.asarray(embeddings, dtype=np.float32)
            self.chunks = list(chunks)

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Return the most similar chunks for a query."""

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")

        if self.embeddings is None or not self.chunks:
            return []

        query_embedding = np.asarray(query_embedding, dtype=np.float32).reshape(-1)

        if query_embedding.shape[0] != self.embeddings.shape[1]:
            raise ValueError("Query embedding dimension does not match")

        # Embeddings are normalized, so dot product equals cosine similarity.
        similarities = self.embeddings @ query_embedding

        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []

        for index in top_indices:
            result = dict(self.chunks[index])
            result["similarity"] = float(similarities[index])
            results.append(result)

        return results

    def __len__(self) -> int:
        return len(self.chunks)
