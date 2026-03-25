"""Thumbnail generation utilities for file preview cards."""

import math
import os

import fitz  # PyMuPDF
from PIL import Image, ImageDraw, ImageFont
from customtkinter import CTkImage

THUMB_W = 120
THUMB_H = 156


def _format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


def _get_font(size: int):
    for name in ["arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "segoeui.ttf"]:
        try:
            return ImageFont.truetype(name, size)
        except (IOError, OSError):
            continue
    return ImageFont.load_default()


def _create_placeholder(ext: str) -> Image.Image:
    """Create a colored placeholder image for non-PDF files."""
    colors = {
        '.docx': (56, 110, 200),
        '.doc': (56, 110, 200),
        '.tex': (40, 140, 75),
        '.latex': (40, 140, 75),
        '.txt': (180, 155, 50),
        '.text': (180, 155, 50),
        '.md': (200, 80, 60),
        '.rst': (200, 80, 60),
        '.csv': (50, 150, 130),
        '.log': (120, 120, 130),
    }
    bg = colors.get(ext, (90, 90, 110))

    img = Image.new("RGB", (THUMB_W, THUMB_H), (35, 35, 50))
    draw = ImageDraw.Draw(img)

    # File icon shape (rounded rectangle)
    margin = 20
    draw.rounded_rectangle(
        [margin, margin + 5, THUMB_W - margin, THUMB_H - margin - 10],
        radius=8, fill=bg, outline=(255, 255, 255, 80), width=1,
    )

    # Extension text
    label = ext.upper().lstrip('.')
    font = _get_font(20)
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(
        ((THUMB_W - tw) // 2, THUMB_H // 2 - 12),
        label, fill=(255, 255, 255), font=font,
    )

    return img


def _create_audio_placeholder(ext: str) -> Image.Image:
    """Create an audio waveform placeholder image."""
    img = Image.new("RGB", (THUMB_W, THUMB_H), (35, 40, 55))
    draw = ImageDraw.Draw(img)

    # Waveform bars
    bar_w = 3
    gap = 3
    center_y = THUMB_H // 2
    num_bars = THUMB_W // (bar_w + gap)

    for i in range(num_bars):
        h = int(15 + 35 * abs(math.sin(i * 0.55 + 0.3)))
        x = i * (bar_w + gap) + gap
        y1 = center_y - h // 2
        y2 = center_y + h // 2
        draw.rectangle([x, y1, x + bar_w, y2], fill=(120, 140, 210))

    # Extension label at bottom
    label = ext.upper().lstrip('.')
    font = _get_font(14)
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(
        ((THUMB_W - tw) // 2, THUMB_H - 28),
        label, fill=(200, 210, 240), font=font,
    )

    return img


def generate_doc_thumbnail(file_path: str) -> tuple[CTkImage, str, int, int]:
    """
    Generate thumbnail for a document file.
    Returns (ctk_image, info_text, page_count, word_count).
    """
    ext = os.path.splitext(file_path)[1].lower()
    size = os.path.getsize(file_path)
    size_text = _format_size(size)
    page_count = 0
    word_count = 0

    try:
        if ext == '.pdf':
            doc = fitz.open(file_path)
            page = doc[0]

            # Render first page as thumbnail
            zoom_x = THUMB_W / page.rect.width
            zoom_y = THUMB_H / page.rect.height
            zoom = min(zoom_x, zoom_y)
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # Pad to exact size if aspect ratio differs
            if img.size != (THUMB_W, THUMB_H):
                padded = Image.new("RGB", (THUMB_W, THUMB_H), (35, 35, 50))
                x = (THUMB_W - img.width) // 2
                y = (THUMB_H - img.height) // 2
                padded.paste(img, (x, y))
                img = padded

            page_count = doc.page_count
            for p in doc:
                word_count += len(p.get_text().split())
            doc.close()

            info = f"{page_count}p · {size_text}"
        else:
            img = _create_placeholder(ext)
            page_count = 1
            info = size_text
    except Exception:
        img = _create_placeholder(ext)
        info = size_text

    ctk_img = CTkImage(light_image=img, dark_image=img, size=(THUMB_W, THUMB_H))
    return ctk_img, info, page_count, word_count


def generate_audio_thumbnail(file_path: str) -> tuple[CTkImage, str]:
    """Generate thumbnail for an audio file. Returns (ctk_image, info_text)."""
    ext = os.path.splitext(file_path)[1].lower()
    size = os.path.getsize(file_path)
    size_text = _format_size(size)

    try:
        img = _create_audio_placeholder(ext)
    except Exception:
        img = Image.new("RGB", (THUMB_W, THUMB_H), (50, 50, 70))

    ctk_img = CTkImage(light_image=img, dark_image=img, size=(THUMB_W, THUMB_H))
    return ctk_img, size_text
