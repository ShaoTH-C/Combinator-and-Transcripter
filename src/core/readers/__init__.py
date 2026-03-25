from .base import BaseReader, DocumentContent
from .pdf_reader import PdfReader
from .docx_reader import DocxReader
from .tex_reader import TexReader
from .txt_reader import TxtReader


READER_MAP = {
    ".pdf": PdfReader,
    ".docx": DocxReader,
    ".tex": TexReader,
    ".txt": TxtReader,
    ".text": TxtReader,
    ".md": TxtReader,
    ".markdown": TxtReader,
    ".rst": TxtReader,
    ".log": TxtReader,
    ".csv": TxtReader,
    ".latex": TexReader,
}


def get_reader(extension: str) -> BaseReader:
    """Return the appropriate reader for the given file extension."""
    ext = extension.lower()
    reader_class = READER_MAP.get(ext)
    if reader_class is None:
        raise ValueError(f"Unsupported file type: {ext}")
    return reader_class()
