
from typing import Any


class EvidenceChecker:
    """
    Checks whether retrieved hotel knowledge contains
    sufficient evidence to support a guest question.
    """

    NO_ANSWER = (
        "I'm sorry, but I couldn't find confirmed information "
        "about that. Please contact the hotel reception "
        "for assistance."
    )

    def check(
        self,
        question: str,
        retrieved_chunks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Perform an initial conservative evidence check.

        This baseline checker looks for meaningful query terms
        in retrieved content. It is a preliminary filter, not
        a complete semantic entailment or factual verification system.
        """

        if not question or not question.strip():
            raise ValueError("Guest question cannot be empty.")

        if not retrieved_chunks:
            return {
                "supported": False,
                "reason": "No retrieved evidence was available.",
                "matched_terms": [],
                "answer": self.NO_ANSWER,
            }

        question_terms = self._extract_terms(question)
        combined_content = " ".join(
            str(chunk.get("content", ""))
            for chunk in retrieved_chunks
        ).lower()

        matched_terms = [
            term for term in question_terms
            if term in combined_content
        ]

        # Require meaningful overlap rather than relying
        # only on the hybrid retrieval score.
        if not question_terms:
            supported = False
        else:
            coverage = len(matched_terms) / len(question_terms)
            supported = coverage >= 0.5

        return {
            "supported": supported,
            "reason": (
                "Relevant query terms were found in retrieved content."
                if supported
                else "Retrieved content does not sufficiently cover the question."
            ),
            "matched_terms": matched_terms,
            "answer": None if supported else self.NO_ANSWER,
        }

    @staticmethod
    def _extract_terms(text: str) -> list[str]:
        """Extract basic meaningful terms from a question."""

        stop_words = {
            "a", "an", "the", "is", "are", "does", "do",
            "can", "could", "would", "will", "may",
            "i", "we", "you", "they", "it", "have",
            "has", "hotel", "property", "there", "this",
            "that", "to", "for", "of", "in", "on",
            "at", "from", "and", "or", "my", "me",
            "your", "please", "tell", "know",
        }

        words = text.lower().replace("-", " ").split()

        return list(dict.fromkeys(
            word.strip(".,?!:;()[]{}\"'")
            for word in words
            if word.strip(".,?!:;()[]{}\"'") not in stop_words
            and len(word.strip(".,?!:;()[]{}\"'")) > 2
        ))
