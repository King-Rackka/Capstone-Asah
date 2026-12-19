"""Document processing for the AI-07 SOP v0 corpus."""

import re
from dataclasses import dataclass
from pathlib import Path


DEFAULT_SOP_PATH = (
    Path(__file__).resolve().parents[2]
    / "sop_docs"
    / "sop-operasional-madani.md"
)

DOCUMENT_VERSION = "v0"
DOCUMENT_STATUS = "draft"

SECTION_PATTERN = re.compile(
    r"^##[ \t]+([^\n]+)$",
    flags=re.MULTILINE,
)

CONFIRMATION_MARKER = "perlu konfirmasi mitra"


@dataclass(frozen=True)
class SopChunk:
    """One complete procedural section from the SOP."""

    chunk_id: str
    title: str
    text: str
    source: str
    section_index: int
    requires_partner_confirmation: bool

    def to_metadata(self) -> dict[str, str | int | bool]:
        """Return metadata compatible with ChromaDB."""

        return {
            "chunk_id": self.chunk_id,
            "title": self.title,
            "source": self.source,
            "document_version": DOCUMENT_VERSION,
            "document_status": DOCUMENT_STATUS,
            "section_index": self.section_index,
            "requires_partner_confirmation": (
                self.requires_partner_confirmation
            ),
        }


def load_sop_chunks(
    path: Path | str = DEFAULT_SOP_PATH,
) -> list[SopChunk]:
    """Load SOP v0 using level-two Markdown headings.

    The introductory document notes are not indexed as
    procedural chunks. Scope restrictions and draft
    disclosures must be handled separately by the RAG
    pipeline.
    """

    path = Path(path)

    content = path.read_text(
        encoding="utf-8-sig"
    )

    if not content.strip():
        raise ValueError("SOP document is empty.")

    headings = list(
        SECTION_PATTERN.finditer(content)
    )

    if not headings:
        raise ValueError(
            "SOP document contains no level-two sections."
        )

    chunks = []
    seen_titles = set()

    for index, heading in enumerate(
        headings,
        start=1,
    ):
        end = (
            headings[index].start()
            if index < len(headings)
            else len(content)
        )

        title = heading.group(1).strip()

        body = content[
            heading.end():end
        ].strip()

        if not title or not body:
            raise ValueError(
                f"Empty SOP section at index {index}."
            )

        normalized_title = " ".join(
            title.casefold().split()
        )

        if normalized_title in seen_titles:
            raise ValueError(
                f"Duplicate SOP section title: {title}"
            )

        seen_titles.add(normalized_title)

        section_text = content[
            heading.start():end
        ].strip()

        chunk = SopChunk(
            chunk_id=f"SOP-{index:03d}",
            title=title,
            text=section_text,
            source=path.name,
            section_index=index,
            requires_partner_confirmation=(
                CONFIRMATION_MARKER
                in section_text.casefold()
            ),
        )

        chunks.append(chunk)

    return chunks