from docx import Document

from .base import BaseReader, DocumentContent


class DocxReader(BaseReader):
    def read(self, file_path: str) -> DocumentContent:
        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs]
        text = "\n".join(paragraphs).strip()
        return self._make_content(file_path, text)
