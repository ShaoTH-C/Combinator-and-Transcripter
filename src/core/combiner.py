import os
from typing import List, Callable

from .readers import get_reader, DocumentContent
from .pdf_writer import CombinedPdfWriter


class DocumentCombiner:
    """Orchestrates reading, bin-packing by word count, and PDF generation."""

    def __init__(self, max_words: int, output_dir: str, base_name: str = "combined"):
        self.max_words = max_words
        self.output_dir = output_dir
        self.base_name = base_name

    def combine(
        self,
        file_paths: List[str],
        progress_callback: Callable[[int, str], None] | None = None,
    ) -> List[str]:
        """
        Combine files into one or more PDFs.
        Returns list of output PDF paths.
        """
        # Phase 1: Read all documents
        documents: List[DocumentContent] = []
        for i, path in enumerate(file_paths):
            if progress_callback:
                progress_callback(
                    int((i / len(file_paths)) * 50),
                    f"Reading: {os.path.basename(path)}",
                )
            ext = os.path.splitext(path)[1]
            reader = get_reader(ext)
            doc = reader.read(path)
            documents.append(doc)

        if not documents:
            return []

        # Phase 2: Bin-pack documents by word count (preserving order)
        bins: List[List[DocumentContent]] = [[]]
        current_word_count = 0

        for doc in documents:
            # If adding this doc would exceed limit AND bin is not empty, start new bin
            if current_word_count + doc.word_count > self.max_words and bins[-1]:
                bins.append([])
                current_word_count = 0
            bins[-1].append(doc)
            current_word_count += doc.word_count

        # Phase 3: Write each bin to a PDF
        writer = CombinedPdfWriter(self.output_dir, self.base_name)
        output_paths = []

        total_docs = sum(len(b) for b in bins)
        docs_written = 0

        for i, bin_docs in enumerate(bins):
            def on_doc_progress(msg, _dw=docs_written, _td=total_docs):
                if progress_callback:
                    pct = 50 + int((_dw / _td) * 50) if _td else 50
                    progress_callback(pct, msg)

            path = writer.write_bin(bin_docs, i + 1, progress_callback=on_doc_progress)
            output_paths.append(path)
            docs_written += len(bin_docs)

        # Rename single-part output to clean name (no _part1)
        output_paths = writer.finalize(output_paths)

        if progress_callback:
            progress_callback(100, "Done!")

        return output_paths

    @staticmethod
    def get_output_folder(output_paths: List[str]) -> str:
        if output_paths:
            return os.path.dirname(output_paths[0])
        return ""
