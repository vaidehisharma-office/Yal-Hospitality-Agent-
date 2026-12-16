
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingGenerator:
    """Generates semantic embeddings for hotel knowledge chunks."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    ):
        self.model_name = model_name

        # Load the model from the local Hugging Face cache.
        self.model = SentenceTransformer(
            model_name,
            local_files_only=True,
        )

    def _prepare_chunk_text(self, chunk: dict[str, Any]) -> str:
        """Combine document metadata with chunk content."""

        return (
            f"Document: {chunk.get('title', '')}\n"
            f"Department: {chunk.get('department', '')}\n"
            f"Content: {chunk['content']}"
        )

    def generate_embeddings(
        self,
        chunks: list[dict[str, Any]],
    ) -> np.ndarray:
        """Convert contextualized chunks into normalized vectors."""

        if not chunks:
            return np.empty((0, 384), dtype=np.float32)

        texts = [
            self._prepare_chunk_text(chunk)
            for chunk in chunks
        ]

        embeddings = self.model.encode(
            texts,
            batch_size=32,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return np.asarray(embeddings, dtype=np.float32)

    def generate_query_embedding(self, query: str) -> np.ndarray:
        """Generate an embedding for a guest's question."""

        if not query or not query.strip():
            raise ValueError("Query cannot be empty")

        embedding = self.model.encode(
            query,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return np.asarray(embedding, dtype=np.float32)
