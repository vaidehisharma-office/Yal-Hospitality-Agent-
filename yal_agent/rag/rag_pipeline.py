
import re
from typing import Any

from yal_agent.rag.document_loader import DocumentLoader
from yal_agent.rag.chunker import TextChunker
from yal_agent.rag.embeddings import EmbeddingGenerator
from yal_agent.rag.vector_store import VectorStore
from yal_agent.rag.retriever import Retriever
from yal_agent.rag.keyword_search import KeywordSearch
from yal_agent.rag.hybrid_retriever import HybridRetriever
from yal_agent.rag.local_evidence_checker import LocalEvidenceChecker


class RAGPipeline:
    """Coordinates hotel document ingestion and knowledge retrieval."""

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 100,
        top_k: int = 5,
        similarity_threshold: float = 0.50,
    ):
        self.document_loader = DocumentLoader()

        self.chunker = TextChunker(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        self.embedding_generator = EmbeddingGenerator()
        self.vector_store = VectorStore()

        self.retriever = Retriever(
            embedding_generator=self.embedding_generator,
            vector_store=self.vector_store,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
        )

        self.keyword_search = KeywordSearch()
        self.hybrid_retriever = None
        self.evidence_checker = LocalEvidenceChecker()

        self.documents: list[dict[str, Any]] = []
        self.chunks: list[dict[str, Any]] = []
        self.is_initialized = False

    def initialize(self) -> dict[str, int]:
        """Load hotel documents and build retrieval indexes."""

        self.documents = self.document_loader.load_documents()

        if not self.documents:
            raise ValueError("No hotel knowledge documents were found.")

        self.chunks = self.chunker.chunk_documents(self.documents)

        if not self.chunks:
            raise ValueError("No chunks were generated.")

        embeddings = self.embedding_generator.generate_embeddings(
            self.chunks
        )

        self.vector_store.add_documents(self.chunks, embeddings)
        self.keyword_search.fit(self.chunks)

        self.hybrid_retriever = HybridRetriever(
        embedding_generator=self.embedding_generator,
        vector_store=self.vector_store,
        keyword_search=self.keyword_search,
        top_k=8,
        candidate_k=40,
        max_chunks_per_document=5,
        )

        self.is_initialized = True

        return {
            "documents_loaded": len(self.documents),
            "chunks_created": len(self.chunks),
            "vectors_stored": len(self.vector_store),
        }

    def retrieve(self, query: str) -> list[dict[str, Any]]:
        """Retrieve using the original semantic-only retriever."""

        if not self.is_initialized:
            raise RuntimeError(
                "RAG pipeline is not initialized. Call initialize() first."
            )

        return self.retriever.retrieve(query)

    @staticmethod
    def _normalize(text: str) -> str:
        """Normalize whitespace and case for evidence matching."""

        return re.sub(r"\s+", " ", str(text)).casefold().strip()

    def _build_verified_context(
        self,
        evidence: dict[str, Any],
        retrieved_chunks: list[dict[str, Any]],
    ) -> str:
        """Build context using individually verified source sentences."""

        evidence_by_topic = evidence.get("evidence_by_topic", {})

        if not evidence_by_topic:
            return ""

        context_parts = []
        included_sentences = set()

        for topic, sentences in evidence_by_topic.items():
            allowed_documents = (
                self.evidence_checker.TOPICS
                .get(topic, {})
                .get("documents", set())
            )

            for sentence in sentences:
                normalized_sentence = self._normalize(sentence)

                if not normalized_sentence:
                    continue

                if normalized_sentence in included_sentences:
                    continue

                source = next(
                    (
                        chunk
                        for chunk in retrieved_chunks
                        if chunk.get("status") == "approved"
                        and chunk.get("document_id") in allowed_documents
                        and normalized_sentence
                        in self._normalize(chunk.get("content", ""))
                    ),
                    None,
                )

                if source is None:
                    continue

                context_parts.append(
                    f"Topic: {topic}\n"
                    f"Source: {source.get('title', 'Hotel document')}\n"
                    f"Document ID: {source.get('document_id', 'Unknown')}\n"
                    f"Verified evidence: {sentence}"
                )

                included_sentences.add(normalized_sentence)

        return "\n\n---\n\n".join(context_parts)

    def _build_uncertain_context(
        self,
        evidence: dict[str, Any],
        retrieved_chunks: list[dict[str, Any]],
    ) -> str:
        """Build context from source-linked uncertain policy statements."""

        uncertain_by_topic = evidence.get(
            "uncertain_evidence_by_topic",
            {},
        )

        if not uncertain_by_topic:
            return ""

        context_parts = []
        included_sentences = set()

        for topic, sentences in uncertain_by_topic.items():
            allowed_documents = (
                self.evidence_checker.TOPICS
                .get(topic, {})
                .get("documents", set())
            )

            for sentence in sentences:
                normalized_sentence = self._normalize(sentence)

                if not normalized_sentence:
                    continue

                if normalized_sentence in included_sentences:
                    continue

                source = next(
                    (
                        chunk
                        for chunk in retrieved_chunks
                        if chunk.get("status") == "approved"
                        and chunk.get("document_id") in allowed_documents
                        and normalized_sentence
                        in self._normalize(chunk.get("content", ""))
                    ),
                    None,
                )

                if source is None:
                    continue

                context_parts.append(
                    f"Topic: {topic}\n"
                    f"Source: {source.get('title', 'Hotel document')}\n"
                    f"Document ID: {source.get('document_id', 'Unknown')}\n"
                    f"Unconfirmed policy details: {sentence}"
                )

                included_sentences.add(normalized_sentence)

        return "\n\n---\n\n".join(context_parts)


    def retrieve_with_evidence(
        self,
        query: str,
    ) -> dict[str, Any]:
        """Retrieve, verify, and release source-linked evidence."""

        if not self.is_initialized or self.hybrid_retriever is None:
            raise RuntimeError(
                "RAG pipeline is not initialized. Call initialize() first."
            )

        if not query or not query.strip():
            raise ValueError("Guest question cannot be empty.")

        results = self.hybrid_retriever.retrieve(query)

        evidence = self.evidence_checker.check(
            question=query,
            retrieved_chunks=results,
        )

        context = ""

        if (
            evidence.get("status") in {"supported", "partial"}
            and evidence.get("can_answer", False)
        ):
            verified_context = self._build_verified_context(
                evidence=evidence,
                retrieved_chunks=results,
            )

            uncertain_context = self._build_uncertain_context(
                evidence=evidence,
                retrieved_chunks=results,
            )

            # Verified evidence must exist before releasing an answer.
            if not verified_context:
                evidence = {
                    **evidence,
                    "status": "unsupported",
                    "supported": False,
                    "can_answer": False,
                    "reason": (
                        "Verified evidence could not be linked "
                        "to its original approved source chunks."
                    ),
                }
            else:
                context = verified_context

                if uncertain_context:
                    context += (
                        "\n\nUNCONFIRMED POLICY DETAILS:\n"
                        + uncertain_context
                    )

        return {
            "chunks": results,
            "evidence": evidence,
            "context": context,
        }


    def get_context(self, query: str) -> str:
        """Preserve the original semantic-only context method."""

        results = self.retrieve(query)

        if not results:
            return ""

        context_parts = []

        for result in results:
            context_parts.append(
                f"Source: {result['title']}\n"
                f"Document ID: {result['document_id']}\n"
                f"Content:\n{result['content']}"
            )

        return "\n\n---\n\n".join(context_parts)
