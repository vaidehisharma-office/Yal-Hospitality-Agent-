
from pathlib import Path
from typing import Any


class DocumentLoader:
    """Loads Markdown knowledge documents and extracts their metadata."""

    def __init__(self, knowledge_dir: str | None = None):
        project_root = Path(__file__).resolve().parents[2]

        if knowledge_dir is None:
            self.knowledge_dir = (
                project_root / "data" / "hotel_knowledge"
            )
        else:
            supplied_path = Path(knowledge_dir)
            self.knowledge_dir = (
                supplied_path
                if supplied_path.is_absolute()
                else project_root / supplied_path
            )

    def _parse_frontmatter(
        self,
        content: str,
    ) -> tuple[dict[str, Any], str]:
        """Extract YAML-style metadata from Markdown."""

        metadata = {}

        if not content.startswith("---"):
            return metadata, content.strip()

        parts = content.split("---", 2)

        if len(parts) < 3:
            return metadata, content.strip()

        frontmatter = parts[1].strip()
        document_text = parts[2].strip()

        for line in frontmatter.splitlines():
            if ":" not in line:
                continue

            key, value = line.split(":", 1)
            metadata[key.strip()] = (
                value.strip().strip('"').strip("'")
            )

        return metadata, document_text

    def load_documents(self) -> list[dict[str, Any]]:
        """Load Markdown documents from the knowledge directory."""

        if not self.knowledge_dir.exists():
            raise FileNotFoundError(
                f"Knowledge directory not found: {self.knowledge_dir}"
            )

        documents = []

        for file_path in sorted(self.knowledge_dir.glob("*.md")):
            content = file_path.read_text(encoding="utf-8")

            metadata, document_text = self._parse_frontmatter(content)

            if not document_text:
                continue

            documents.append({
                "document_id": metadata.get(
                    "document_id", file_path.stem
                ),
                "title": metadata.get("title", file_path.stem),
                "department": metadata.get("department", "General"),
                "version": metadata.get("version", "1.0"),
                "status": metadata.get("status", "unknown"),
                "property": metadata.get("property", "Unknown"),
                "source": file_path.name,
                "content": document_text,
            })

        return documents
