
import re
from typing import Any


class TextChunker:
    """Splits hotel documents into chunks while preserving Markdown sections."""

    HEADING_PATTERN = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*$")
    LIST_PATTERN = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 100,
    ):
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero")

        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be non-negative and smaller than chunk_size"
            )

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def _paragraph_units(self, paragraph: str) -> list[str]:
        """Keep list items together and split prose at sentence boundaries."""

        lines = [
            line.strip()
            for line in paragraph.splitlines()
            if line.strip()
        ]

        if not lines:
            return []

        if all(self.LIST_PATTERN.match(line) for line in lines):
            return lines

        text = " ".join(lines)

        return [
            sentence.strip()
            for sentence in re.split(r"(?<=[.!?])\s+", text)
            if sentence.strip()
        ]

    def _split_section(
        self,
        heading_path: list[str],
        section_text: str,
    ) -> list[str]:
        """Create chunks that retain their section-heading context."""

        heading = "\n".join(heading_path)
        prefix_length = len(heading) + (1 if heading else 0)
        available_size = max(1, self.chunk_size - prefix_length)

        paragraphs = [
            paragraph.strip()
            for paragraph in re.split(r"\n\s*\n", section_text)
            if paragraph.strip()
        ]

        units = []

        for paragraph in paragraphs:
            units.extend(self._paragraph_units(paragraph))

        if not units:
            return []

        chunks = []
        current_units = []

        def build_chunk(items: list[str]) -> str:
            body = "\n".join(items)
            return f"{heading}\n{body}" if heading else body

        def flush() -> None:
            if current_units:
                chunks.append(build_chunk(current_units))

        for unit in units:
            if len(unit) > available_size:
                flush()
                current_units = []
                chunks.append(build_chunk([unit]))
                continue

            candidate = "\n".join(current_units + [unit])

            if len(candidate) <= available_size:
                current_units.append(unit)
                continue

            flush()

            # Retain a small overlap of complete preceding units.
            overlap_units = []
            overlap_length = 0

            for previous in reversed(current_units):
                added_length = len(previous) + (
                    1 if overlap_units else 0
                )

                if overlap_length + added_length > self.chunk_overlap:
                    break

                overlap_units.insert(0, previous)
                overlap_length += added_length

            current_units = overlap_units + [unit]

            while (
                len("\n".join(current_units)) > available_size
                and overlap_units
            ):
                overlap_units.pop(0)
                current_units = overlap_units + [unit]

        flush()
        return chunks

    def _split_text(self, text: str) -> list[str]:
        """Split Markdown by sections and preserve heading context."""

        sections = []
        heading_stack = []
        current_body = []

        def save_section() -> None:
            if current_body:
                heading_path = [
                    heading
                    for _, heading in heading_stack
                ]
                sections.extend(
                    self._split_section(
                        heading_path,
                        "\n".join(current_body),
                    )
                )

        for line in text.splitlines():
            match = self.HEADING_PATTERN.match(line)

            if match:
                save_section()

                level = len(match.group(1))
                heading_stack = [
                    item
                    for item in heading_stack
                    if item[0] < level
                ]

                heading_stack.append((level, line.strip()))
                current_body = []
            else:
                current_body.append(line)

        save_section()
        return sections

    def chunk_documents(
        self,
        documents: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Chunk documents while preserving their metadata."""

        all_chunks = []

        for document in documents:
            text_chunks = self._split_text(document["content"])

            for index, chunk_text in enumerate(text_chunks):
                chunk = {
                    "chunk_id": (
                        f"{document['document_id']}_CHUNK_{index + 1}"
                    ),
                    "document_id": document["document_id"],
                    "title": document["title"],
                    "department": document["department"],
                    "version": document["version"],
                    "status": document["status"],
                    "property": document["property"],
                    "source": document["source"],
                    "chunk_index": index,
                    "content": chunk_text,
                }

                all_chunks.append(chunk)

        return all_chunks
