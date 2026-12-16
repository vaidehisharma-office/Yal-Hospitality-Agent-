
from typing import Any

from yal_agent.rag.embeddings import EmbeddingGenerator
from yal_agent.rag.vector_store import VectorStore


class Retriever:
    """Retrieves relevant approved hotel knowledge for guest questions."""

    def __init__(
        self,
        embedding_generator: EmbeddingGenerator,
        vector_store: VectorStore,
        top_k: int = 5,
        similarity_threshold: float = 0.50,
    ):
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")

        if not -1.0 <= similarity_threshold <= 1.0:
            raise ValueError("Invalid similarity threshold")

        self.embedding_generator = embedding_generator
        self.vector_store = vector_store
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold

    def retrieve(self, query: str) -> list[dict[str, Any]]:
        """Retrieve relevant approved hotel knowledge."""

        if not query or not query.strip():
            raise ValueError("Guest question cannot be empty")

        query_embedding = (
            self.embedding_generator.generate_query_embedding(query)
        )

        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.top_k,
        )

        approved_results = [
            result
            for result in results
            if result.get("status") == "approved"
        ]

        if not approved_results:
            return []

        if approved_results[0]["similarity"] < self.similarity_threshold:
            return []

        return approved_results
