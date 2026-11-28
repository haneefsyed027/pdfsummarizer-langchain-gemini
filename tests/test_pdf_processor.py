from io import BytesIO
from types import SimpleNamespace

import pytest
from pypdf import PdfWriter

import pdf_processor
from pdf_processor import PDFProcessor


class FakePage:
    def __init__(self, text, raises=False):
        self.text = text
        self.raises = raises

    def extract_text(self):
        if self.raises:
            raise RuntimeError("bad page")
        return self.text


def test_clean_text_normalizes_whitespace():
    processor = PDFProcessor()
    result = processor.clean_text(" a  b \t c \n\n\n\nd ")
    assert result == "a b c\n\nd"


def test_extract_text_from_pdf_skips_unreadable_pages(monkeypatch):
    reader = SimpleNamespace(
        pages=[FakePage("A"), FakePage("", raises=True), FakePage("B")],
        metadata=None,
    )
    monkeypatch.setattr(pdf_processor, "PdfReader", lambda _: reader)
    result = PDFProcessor().extract_text_from_pdf(BytesIO())
    assert result == "A\n\nB"


def test_chunk_text_respects_max_tokens():
    processor = PDFProcessor()
    text = "First sentence. Second sentence. Third sentence. Fourth sentence."
    chunks = processor.chunk_text(text, max_tokens=10)
    assert len(chunks) > 1
    assert all(processor.count_tokens(chunk) <= 10 for chunk in chunks)


def test_chunk_text_hard_splits_oversized_sentence():
    processor = PDFProcessor()
    chunks = processor.chunk_text("word " * 200, max_tokens=20)
    assert len(chunks) > 1
    assert all(processor.count_tokens(chunk) <= 20 for chunk in chunks)


def test_chunk_text_rejects_empty_text():
    with pytest.raises(ValueError, match="No extractable text"):
        PDFProcessor().chunk_text("   ", max_tokens=100)


def test_get_pdf_metadata_reads_writer_metadata():
    buffer = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_metadata({"/Title": "Sample", "/Author": "Tester", "/Subject": "Testing"})
    writer.write(buffer)
    buffer.seek(0)

    metadata = PDFProcessor().get_pdf_metadata(buffer)
    assert metadata["num_pages"] == 1
    assert metadata["title"] == "Sample"
    assert metadata["author"] == "Tester"
    assert metadata["subject"] == "Testing"
