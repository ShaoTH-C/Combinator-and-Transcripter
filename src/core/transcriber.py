import os
from typing import Callable, List

# Suppress HuggingFace symlink warning on Windows
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def _sanitize_text(text: str) -> str:
    """Make text safe for FPDF2 built-in Helvetica font."""
    replacements = {
        '\u2018': "'", '\u2019': "'",
        '\u201c': '"', '\u201d': '"',
        '\u2013': '-', '\u2014': '--',
        '\u2026': '...', '\u00a0': ' ',
        '\ufeff': '', '\u200b': '',
        '\u2009': ' ', '\u200a': ' ',
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode('latin-1', errors='replace').decode('latin-1')


class AudioTranscriber:
    """Transcribes audio files using faster-whisper."""

    def __init__(self, model_size: str = "large-v3", device: str = "auto",
                 compute_type: str = "auto", download_root: str | None = None):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.download_root = download_root
        self._model = None

    def _load_model(self, progress_callback: Callable[[int, str], None] | None = None):
        if self._model is not None:
            return

        from faster_whisper import WhisperModel

        # Check if model needs downloading
        needs_download = True
        if self.download_root:
            model_dir = os.path.join(self.download_root,
                                     f"models--Systran--faster-whisper-{self.model_size}")
            needs_download = not os.path.isdir(model_dir)

        if needs_download and progress_callback:
            progress_callback(0, f"Downloading Whisper model ({self.model_size})... this may take a few minutes")

        kwargs = {
            "device": self.device,
            "compute_type": self.compute_type,
        }
        if self.download_root:
            kwargs["download_root"] = self.download_root

        try:
            self._model = WhisperModel(self.model_size, **kwargs)
        except Exception as e:
            # If GPU loading fails, retry on CPU
            if self.device != "cpu":
                print(f"[WARNING] Failed to load model on GPU: {e}")
                print("[INFO] Retrying on CPU...")
                if progress_callback:
                    progress_callback(0, "GPU failed, loading model on CPU instead...")
                kwargs["device"] = "cpu"
                kwargs["compute_type"] = "int8"
                self._model = WhisperModel(self.model_size, **kwargs)
            else:
                raise

        if progress_callback:
            progress_callback(0, "Model loaded. Starting transcription...")

    def transcribe_file(self, audio_path: str) -> str:
        """Transcribe a single audio file and return the text."""
        self._load_model()
        print(f"[INFO] Starting transcription: {os.path.basename(audio_path)}", flush=True)
        segments, info = self._model.transcribe(
            audio_path, beam_size=5, vad_filter=True,
        )
        print(f"[INFO] Language: {info.language} (prob={info.language_probability:.2f}), "
              f"duration: {info.duration:.1f}s", flush=True)
        parts = []
        for seg in segments:
            parts.append(seg.text.strip())
            if len(parts) % 50 == 0:
                print(f"[INFO] ...processed {len(parts)} segments so far", flush=True)
        print(f"[INFO] Done: {len(parts)} segments total", flush=True)
        return " ".join(parts)

    def transcribe_files(
        self,
        file_paths: List[str],
        output_dir: str,
        folder_name: str,
        progress_callback: Callable[[int, str], None] | None = None,
    ) -> str:
        """
        Transcribe multiple audio files.
        Returns path to the output transcript folder.
        """
        # Load model first (may download)
        self._load_model(progress_callback)

        os.makedirs(output_dir, exist_ok=True)

        results = []
        for i, path in enumerate(file_paths):
            filename = os.path.basename(path)
            if progress_callback:
                progress_callback(
                    int((i / len(file_paths)) * 90),
                    f"Transcribing ({i + 1}/{len(file_paths)}): {filename}",
                )
            try:
                transcript = self.transcribe_file(path)
            except Exception as e:
                transcript = f"[Error transcribing this file: {e}]"
                print(f"[WARNING] Failed to transcribe {filename}: {e}")
            results.append((filename, transcript))

        # Save as text file
        txt_parts = []
        for filename, transcript in results:
            txt_parts.append(f"===== {filename} =====\n\n{transcript}")
        full_text = "\n\n\n".join(txt_parts)

        txt_path = os.path.join(output_dir, f"{folder_name}.txt")
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(full_text)

        # Also save as PDF
        if progress_callback:
            progress_callback(95, "Saving PDF...")
        try:
            self._save_as_pdf(results, output_dir, folder_name)
        except Exception as e:
            print(f"[WARNING] PDF generation failed: {e}. Text file was saved successfully.")

        if progress_callback:
            progress_callback(100, "Done!")

        return output_dir

    def _save_as_pdf(self, results: List[tuple[str, str]], output_dir: str, base_name: str):
        from fpdf import FPDF

        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=20)

        font_dir = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts")
        font_path = os.path.join(font_dir, "DejaVuSans.ttf")
        bold_font_path = os.path.join(font_dir, "DejaVuSans-Bold.ttf")
        if os.path.exists(font_path):
            pdf.add_font("DejaVu", "", font_path)
            pdf.add_font("DejaVu", "B", bold_font_path if os.path.exists(bold_font_path) else font_path)
            body_font = "DejaVu"
            sanitize = False
        else:
            body_font = "Helvetica"
            sanitize = True

        for filename, transcript in results:
            pdf.add_page()

            header = _sanitize_text(filename) if sanitize else filename
            pdf.set_font(body_font, "B", 14)
            pdf.set_fill_color(230, 240, 230)
            pdf.cell(0, 12, f"  {header}", new_x="LMARGIN", new_y="NEXT", fill=True)
            pdf.ln(4)
            pdf.set_draw_color(100, 160, 100)
            pdf.set_line_width(0.5)
            pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
            pdf.ln(6)

            body = _sanitize_text(transcript) if sanitize else transcript
            pdf.set_font(body_font, "", 11)
            pdf.set_text_color(30, 30, 30)

            # Write in chunks to handle large transcripts
            lines = body.split('\n')
            chunk_size = 200
            for start in range(0, len(lines), chunk_size):
                chunk = '\n'.join(lines[start:start + chunk_size])
                pdf.multi_cell(0, 6, chunk)

        pdf_path = os.path.join(output_dir, f"{base_name}.pdf")
        pdf.output(pdf_path)
