from pylatexenc.latex2text import LatexNodes2Text

from .base import BaseReader, DocumentContent


class TexReader(BaseReader):
    def read(self, file_path: str) -> DocumentContent:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            latex_content = f.read()
        converter = LatexNodes2Text()
        text = converter.latex_to_text(latex_content).strip()
        return self._make_content(file_path, text)
