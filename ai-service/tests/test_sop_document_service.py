import pytest

from app.services.sop_document_service import (
    DEFAULT_SOP_PATH,
    SopChunk,
    load_sop_chunks,
)


def test_load_actual_sop_document():
    chunks = load_sop_chunks()

    assert len(chunks) == 17

    assert all(
        isinstance(chunk, SopChunk)
        for chunk in chunks
    )

    assert chunks[0].chunk_id == "SOP-001"
    assert chunks[-1].chunk_id == "SOP-017"

    assert chunks[6].title == (
        "Prosedur mencatat transaksi penjualan di kasir"
    )


def test_actual_sop_confirmation_markers():
    chunks = load_sop_chunks()

    actual = {
        chunk.chunk_id
        for chunk in chunks
        if chunk.requires_partner_confirmation
    }

    assert actual == {
        "SOP-001",
        "SOP-006",
        "SOP-008",
        "SOP-010",
        "SOP-011",
        "SOP-012",
        "SOP-013",
    }


def test_actual_sop_metadata():
    chunks = load_sop_chunks()

    for index, chunk in enumerate(
        chunks,
        start=1,
    ):
        metadata = chunk.to_metadata()

        assert metadata["chunk_id"] == (
            f"SOP-{index:03d}"
        )

        assert metadata["title"] == chunk.title

        assert metadata["source"] == (
            DEFAULT_SOP_PATH.name
        )

        assert metadata["section_index"] == index

        assert metadata["document_version"] == "v0"

        assert metadata["document_status"] == "draft"

        assert isinstance(
            metadata["requires_partner_confirmation"],
            bool,
        )


def test_section_content_preserved():
    chunks = load_sop_chunks()

    for chunk in chunks:
        assert chunk.text.startswith(
            f"## {chunk.title}"
        )

        assert "Sumber:" in chunk.text

        assert chunk.text.strip()


def test_intro_not_indexed_and_subheading_preserved(
    tmp_path,
):
    path = tmp_path / "sample.md"

    path.write_text(
        "# SOP Test\n\n"
        "Introduction and scope restrictions.\n\n"
        "## Section A\n\n"
        "Procedure A.\n\n"
        "### Additional explanation\n\n"
        "More details.\n\n"
        "## Section B\n\n"
        "Procedure B.\n",
        encoding="utf-8",
    )

    chunks = load_sop_chunks(path)

    assert len(chunks) == 2

    assert "Introduction" not in chunks[0].text

    assert "### Additional explanation" in (
        chunks[0].text
    )

    assert "Procedure B." not in chunks[0].text

    assert chunks[1].title == "Section B"


def test_confirmation_marker_case_insensitive(
    tmp_path,
):
    path = tmp_path / "sample.md"

    path.write_text(
        "## Section A\n\n"
        "Procedure A.\n\n"
        "*(PERLU KONFIRMASI MITRA)*\n",
        encoding="utf-8",
    )

    chunks = load_sop_chunks(path)

    assert chunks[0].requires_partner_confirmation


def test_empty_document(tmp_path):
    path = tmp_path / "empty.md"

    path.write_text(
        "   \n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="SOP document is empty",
    ):
        load_sop_chunks(path)


def test_document_without_sections(tmp_path):
    path = tmp_path / "invalid.md"

    path.write_text(
        "# SOP\n\nNo procedural sections.",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="no level-two sections",
    ):
        load_sop_chunks(path)


def test_empty_section(tmp_path):
    path = tmp_path / "invalid.md"

    path.write_text(
        "## Section A\n\n"
        "## Section B\n\n"
        "Procedure B.",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="Empty SOP section",
    ):
        load_sop_chunks(path)


def test_duplicate_section_title(tmp_path):
    path = tmp_path / "duplicate.md"

    path.write_text(
        "## Section A\n\n"
        "First procedure.\n\n"
        "## section a\n\n"
        "Second procedure.",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="Duplicate SOP section title",
    ):
        load_sop_chunks(path)


def test_missing_document(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_sop_chunks(
            tmp_path / "missing.md"
        )