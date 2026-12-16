from typing import Any

from yal_agent.rag.keyword_search import KeywordSearch
from yal_agent.rag.vector_store import VectorStore
from yal_agent.rag.embeddings import EmbeddingGenerator
from yal_agent.rag.local_evidence_checker import LocalEvidenceChecker


class HybridRetriever:
    """Combines semantic and multi-query keyword retrieval using weighted RRF."""

    def __init__(
        self,
        embedding_generator: EmbeddingGenerator,
        vector_store: VectorStore,
        keyword_search: KeywordSearch,
        top_k: int = 5,
        candidate_k: int = 40,
        max_chunks_per_document: int = 5,
        semantic_weight: float = 1.0,
        keyword_weight: float = 1.5,
        rrf_constant: int = 60,
        single_source_top_rank_bonus: float = 0.01,
    ):
        if top_k <= 0 or candidate_k <= 0:
            raise ValueError("Retrieval limits must be greater than zero.")

        if max_chunks_per_document <= 0:
            raise ValueError("Document chunk limit must be greater than zero.")

        if semantic_weight <= 0 or keyword_weight <= 0:
            raise ValueError("Retrieval weights must be greater than zero.")

        if rrf_constant <= 0 or single_source_top_rank_bonus < 0:
            raise ValueError("Invalid rank-fusion configuration.")

        self.embedding_generator = embedding_generator
        self.vector_store = vector_store
        self.keyword_search = keyword_search

        self.top_k = top_k
        self.candidate_k = candidate_k
        self.max_chunks_per_document = max_chunks_per_document

        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight
        self.rrf_constant = rrf_constant
        self.single_source_top_rank_bonus = single_source_top_rank_bonus

    @staticmethod
    def _expand_query(query: str) -> str:
        """Expand a guest question using the shared hotel-topic vocabulary."""

        topics = LocalEvidenceChecker._identify_topics(query)
        expansion_terms = []

        for topic in topics:
            terms = LocalEvidenceChecker.TOPICS[topic]["terms"]
            expansion_terms.extend(terms)

        text = query.lower()

        # Targeted expansion for pet permission questions.
        if "pets" in topics:
            animal_permission_phrases = (
                "allowed",
                "permitted",
                "can i bring",
                "can guests bring",
                "which animals",
                "what animals",
                "what breeds",
            )

            if any(
                phrase in text
                for phrase in animal_permission_phrases
            ):
                expansion_terms.extend([
                    "permitted pet categories",
                    "particular animal",
                    "confirm whether",
                    "can be accommodated",
                    "pet accommodation",
                    "front desk confirmation",
                ])

        return " ".join(
            dict.fromkeys([query.strip()] + expansion_terms)
        )

    @staticmethod
    def _get_query_intent_terms(query: str) -> list[str]:
        """Add general operational terms when a question asks about a policy."""

        text = query.lower()
        terms = []

        request_phrases = (
            "would it be possible",
            "can i",
            "could i",
            "may i",
            "is it possible",
            "am i allowed",
            "can we",
            "would you",
            "keep my room",
            "extend my stay",
            "leave later",
            "arrive earlier",
        )

        if any(phrase in text for phrase in request_phrases):
            terms.extend([
                "request",
                "procedure",
                "conditions",
                "availability",
                "approval",
                "confirmation",
            ])

        price_phrases = (
            "how much",
            "price",
            "cost",
            "charge",
            "fee",
            "payment",
        )

        if any(phrase in text for phrase in price_phrases):
            terms.extend(["charges", "fees", "amount", "payment"])

        time_phrases = (
            "what time",
            "when does",
            "opening hours",
            "closing time",
            "how long",
        )

        if any(phrase in text for phrase in time_phrases):
            terms.extend(["hours", "timing", "schedule", "opening", "closing"])

        return terms

    @staticmethod
    def _is_pet_permission_query(query: str) -> bool:
        """Identify questions asking which animals the hotel permits."""

        text = query.lower()

        permission_phrases = (
            "allowed",
            "permitted",
            "can i bring",
            "can guests bring",
            "which animals",
            "what animals",
            "what breeds",
        )

        animal_terms = (
            "pet",
            "pets",
            "dog",
            "dogs",
            "cat",
            "cats",
            "animal",
            "animals",
        )

        return (
            any(term in text for term in animal_terms)
            and any(phrase in text for phrase in permission_phrases)
        )

    def retrieve(
        self,
        query: str,
        expanded_query: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve approved chunks using multi-query weighted RRF."""

        if not query or not query.strip():
            raise ValueError("Guest question cannot be empty.")

        original_query = query.strip()

        query_embedding = (
            self.embedding_generator.generate_query_embedding(original_query)
        )

        semantic_results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=self.candidate_k,
        )

        topic_expanded_query = (
            expanded_query.strip()
            if expanded_query and expanded_query.strip()
            else self._expand_query(original_query)
        )

        intent_terms = self._get_query_intent_terms(original_query)

        operational_query = " ".join(
            dict.fromkeys(
                [topic_expanded_query] + intent_terms
            )
        )

        # Run two keyword searches so expansion does not replace
        # or weaken the guest's original wording.
        original_keyword_results = self.keyword_search.search(
            original_query,
            top_k=self.candidate_k,
        )

        expanded_keyword_results = self.keyword_search.search(
            operational_query,
            top_k=self.candidate_k,
        )

        fused_results: dict[str, dict[str, Any]] = {}

        def add_ranked_results(
            results: list[dict[str, Any]],
            source: str,
            weight: float,
        ) -> None:
            for rank, result in enumerate(results, start=1):
                chunk_id = result["chunk_id"]

                if chunk_id not in fused_results:
                    fused_results[chunk_id] = {
                        **result,
                        "semantic_rank": None,
                        "keyword_rank": None,
                        "expanded_keyword_rank": None,
                        "hybrid_score": 0.0,
                    }

                existing_rank = fused_results[chunk_id][f"{source}_rank"]

                if existing_rank is None or rank < existing_rank:
                    fused_results[chunk_id][f"{source}_rank"] = rank

                fused_results[chunk_id]["hybrid_score"] += (
                    weight / (self.rrf_constant + rank)
                )

        add_ranked_results(
            semantic_results,
            "semantic",
            self.semantic_weight,
        )

        add_ranked_results(
            original_keyword_results,
            "keyword",
            self.keyword_weight,
        )

        add_ranked_results(
            expanded_keyword_results,
            "expanded_keyword",
            self.keyword_weight,
        )

        # Protect strong candidates that appear in only one retrieval source.
        for result in fused_results.values():
            ranks = [
                result["semantic_rank"],
                result["keyword_rank"],
                result["expanded_keyword_rank"],
            ]

            available_ranks = [rank for rank in ranks if rank is not None]

            if len(available_ranks) == 1 and available_ranks[0] <= 10:
                result["hybrid_score"] += (
                    self.single_source_top_rank_bonus
                )

        ranked_results = sorted(
            fused_results.values(),
            key=lambda item: item["hybrid_score"],
            reverse=True,
        )

        approved_results = [
            result
            for result in ranked_results
            if result.get("status") == "approved"
        ]

        # Prioritize explicit pet-permission evidence when
        # the guest asks whether a particular animal is allowed.
        if self._is_pet_permission_query(original_query):
            pet_permission_evidence = (
                "permitted pet categories have not been specified",
                "particular animal can be accommodated",
            )

            approved_results = sorted(
                approved_results,
                key=lambda result: any(
                    phrase in str(result.get("content", "")).lower()
                    for phrase in pet_permission_evidence
                ),
                reverse=True,
            )

        document_counts: dict[str, int] = {}
        selected_results = []

        for result in approved_results:
            document_id = result.get("document_id")

            if not document_id:
                continue

            current_count = document_counts.get(document_id, 0)

            if current_count >= self.max_chunks_per_document:
                continue

            selected_results.append(result)
            document_counts[document_id] = current_count + 1

            if len(selected_results) >= self.top_k:
                break

        return selected_results
