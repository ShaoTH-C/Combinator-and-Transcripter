from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DocumentContent:
    text: str
    word_count: int
    source_path: str
    filename: str


class BaseReader(ABC):
    @abstractmethod
    def read(self, file_path: str) -> DocumentContent:
        """Extract text content from a file."""
        ...

    @staticmethod
    def count_words(text: str) -> int:
        return len(text.split())

    def _make_content(self, file_path: str, text: str) -> DocumentContent:
        return DocumentContent(
            text=text,
            word_count=self.count_words(text),
            source_path=file_path,
            filename=Path(file_path).name,
        )
