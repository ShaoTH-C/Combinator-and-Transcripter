import fitz  # PyMuPDF

from .base import BaseReader, DocumentContent


class PdfReader(BaseReader):
    def read(self, file_path: str) -> DocumentContent:
        text_parts = []
        with fitz.open(file_path) as doc:
            for page in doc:
                text_parts.append(page.get_text())
        text = "\n".join(text_parts).strip()
        return self._make_content(file_path, text)
