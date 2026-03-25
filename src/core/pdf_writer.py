import os
from datetime import datetime
from typing import List, Callable

import fitz  # PyMuPDF
from fpdf import FPDF


def _sanitize_text(text: str) -> str:
    """Remove characters that FPDF2 can't handle with built-in fonts."""
    replacements = {
        '\u2018': "'", '\u2019': "'",
        '\u201c': '"', '\u201d': '"',
        '\u2013': '-', '\u2014': '--',
        '\u2026': '...',
        '\u00a0': ' ',
        '\ufeff': '',
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode('latin-1', errors='replace').decode('latin-1')


def _add_filename_banner(page, filename: str):
    """Draw a compact filename banner at the top of a PDF page."""
    w = page.rect.width
    banner_h = 26

    # Semi-transparent dark background
    rect = fitz.Rect(0, 0, w, banner_h)
    page.draw_rect(rect, color=None, fill=(0.15, 0.15, 0.25), fill_opacity=0.88)

    # Accent line at bottom of banner
    page.draw_line(
        fitz.Point(0, banner_h),
        fitz.Point(w, banner_h),
        color=(0.6, 0.5, 0.9),
        width=1.5,
    )

    # Filename text in white
    safe_name = _sanitize_text(filename)
    page.insert_text(
        fitz.Point(14, banner_h - 8),
        safe_name,
        fontsize=11,
        fontname="helv",
        color=(1, 1, 1),
    )


def _text_to_pdf_bytes(text: str) -> bytes:
    """Convert plain text content into a PDF. Returns PDF bytes."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    safe_text = _sanitize_text(text)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(30, 30, 30)

    lines = safe_text.split('\n')
    chunk_size = 200
    for start in range(0, len(lines), chunk_size):
        chunk = '\n'.join(lines[start:start + chunk_size])
        pdf.multi_cell(0, 6, chunk)

    return pdf.output()


class CombinedPdfWriter:
    """Merges PDF pages directly, preserving images, fonts, and layout."""

    def __init__(self, output_dir: str, base_name: str = "combined"):
        self.output_dir = output_dir
        self.base_name = base_name

    def write_bin(
        self,
        documents: list,
        part_number: int,
        progress_callback: Callable[[str], None] | None = None,
    ) -> str:
        """
        Merge documents into a single PDF, preserving original pages for PDFs.
        A compact filename banner is overlaid on the first page of each document section.
        """
        output_pdf = fitz.open()
        doc_start_pages: list[tuple[int, str]] = []

        for i, doc in enumerate(documents):
            if progress_callback:
                progress_callback(f"Merging: {doc.filename} ({i + 1}/{len(documents)})")

            start_idx = len(output_pdf)

            if doc.source_path.lower().endswith('.pdf'):
                src_doc = fitz.open(doc.source_path)
                output_pdf.insert_pdf(src_doc)
                src_doc.close()
            else:
                text_pdf_bytes = _text_to_pdf_bytes(doc.text)
                text_doc = fitz.open(stream=text_pdf_bytes, filetype="pdf")
                output_pdf.insert_pdf(text_doc)
                text_doc.close()

            doc_start_pages.append((start_idx, doc.filename))

        # Add filename banners to the first page of each document section
        for page_idx, filename in doc_start_pages:
            _add_filename_banner(output_pdf[page_idx], filename)

        filename = f"{self.base_name}_part{part_number}.pdf"
        output_path = os.path.join(self.output_dir, filename)
        output_pdf.save(output_path)
        output_pdf.close()
        return output_path

    def finalize(self, output_paths: list[str]) -> list[str]:
        """If only one part, rename to clean name without _part1."""
        if len(output_paths) == 1:
            old_path = output_paths[0]
            new_path = os.path.join(self.output_dir, f"{self.base_name}.pdf")
            if old_path != new_path:
                if os.path.exists(new_path):
                    os.remove(new_path)
                os.rename(old_path, new_path)
                return [new_path]
        return output_paths
