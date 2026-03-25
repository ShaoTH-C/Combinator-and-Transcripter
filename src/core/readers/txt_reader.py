from .base import BaseReader, DocumentContent


class TxtReader(BaseReader):
    def read(self, file_path: str) -> DocumentContent:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read().strip()
        return self._make_content(file_path, text)
