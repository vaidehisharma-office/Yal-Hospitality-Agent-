
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class KeywordSearch:
    """Finds relevant hotel knowledge using TF-IDF keyword matching."""

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )

        self.chunks: list[dict[str, Any]] = []
        self.document_vectors = None
        self.is_fitted = False

    def fit(self, chunks: list[dict[str, Any]]) -> None:
        """Build the keyword-search index from hotel knowledge chunks."""

        if not chunks:
            raise ValueError("Cannot build keyword index from empty chunks.")

        self.chunks = list(chunks)

        texts = [
            (
                f"{chunk.get('title', '')} "
                f"{chunk.get('department', '')} "
                f"{chunk['content']}"
            )
            for chunk in chunks
        ]

        self.document_vectors = self.vectorizer.fit_transform(texts)
        self.is_fitted = True

    def search(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Return the most relevant chunks using keyword similarity."""

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        if not self.is_fitted:
            raise RuntimeError("Keyword index is not initialized.")

        query_vector = self.vectorizer.transform([query])

        similarities = cosine_similarity(
            query_vector,
            self.document_vectors,
        ).flatten()

        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []

        for index in top_indices:
            if similarities[index] <= 0:
                continue

            result = dict(self.chunks[index])
            result["keyword_similarity"] = float(similarities[index])
            results.append(result)

        return results
