import logging
import re

import tiktoken
from pypdf import PdfReader

logger = logging.getLogger(__name__)


class PDFProcessor:
    def __init__(self):
        self.encoding = tiktoken.get_encoding("cl100k_base")

    def extract_text_from_pdf(self, pdf_file) -> str:
        try:
            if hasattr(pdf_file, "seek"):
                pdf_file.seek(0)
            reader = PdfReader(pdf_file)
            pages = []
            for page_num, page in enumerate(reader.pages, 1):
                try:
                    pages.append(page.extract_text() or "")
                except Exception as exc:
                    logger.warning("Skipping page %d: %s", page_num, exc)
            return "\n\n".join(pages)
        except Exception as exc:
            raise RuntimeError(f"Error reading PDF: {exc}") from exc

    def clean_text(self, text: str) -> str:
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r" ?\n ?", "\n", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def count_tokens(self, text: str) -> int:
        return len(self.encoding.encode(text, disallowed_special=()))

    def chunk_text(self, text: str, max_tokens: int = 8000) -> list[str]:
        if max_tokens < 1:
            raise ValueError("max_tokens must be at least 1")
        if not text.strip():
            raise ValueError("No extractable text found; the PDF may contain scanned images")

        pieces = []
        for sentence in re.split(r"(?<=[.!?])\s+", text.strip()):
            tokens = self.encoding.encode(sentence, disallowed_special=())
            if len(tokens) > max_tokens:
                for start in range(0, len(tokens), max_tokens):
                    part = tokens[start:start + max_tokens]
                    pieces.append((self.encoding.decode(part), len(part)))
            else:
                pieces.append((sentence, len(tokens)))

        chunks = []
        current = []
        current_tokens = 0
        for piece, token_count in pieces:
            if current and current_tokens + token_count + 1 > max_tokens:
                chunks.append(" ".join(current))
                current = []
                current_tokens = 0
            current.append(piece)
            current_tokens += token_count + 1
        if current:
            chunks.append(" ".join(current))
        return chunks

    def get_pdf_metadata(self, pdf_file) -> dict:
        try:
            if hasattr(pdf_file, "seek"):
                pdf_file.seek(0)
            reader = PdfReader(pdf_file)
            meta = reader.metadata or {}

            def field(key):
                return meta.get(key) or "Unknown"

            return {
                "num_pages": len(reader.pages),
                "title": field("/Title"),
                "author": field("/Author"),
                "subject": field("/Subject"),
            }
        except Exception as exc:
            return {"error": str(exc)}
