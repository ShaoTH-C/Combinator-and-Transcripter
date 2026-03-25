import os
import subprocess
import sys
import threading
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .widgets import FileGrid
from .thumbnails import generate_doc_thumbnail
from src.core.settings import get as get_setting, save as save_setting


SUPPORTED_FILETYPES = [
    ("All Supported", "*.pdf *.docx *.tex *.latex *.txt *.text *.md *.rst *.csv *.log"),
    ("PDF", "*.pdf"),
    ("Word", "*.docx"),
    ("LaTeX", "*.tex *.latex"),
    ("Text", "*.txt *.text *.md *.rst"),
    ("All Files", "*.*"),
]


class CombinerTab(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._worker_thread = None
        self._total_pages = 0
        self._total_words = 0
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)

        row = 0

        # Title
        title = ctk.CTkLabel(
            self, text="Document Combiner",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        title.grid(row=row, column=0, sticky="w", padx=20, pady=(16, 0))
        row += 1

        subtitle = ctk.CTkLabel(
            self, text="Combine PDFs, Word docs, LaTeX, and text files into merged PDFs",
            font=ctk.CTkFont(size=12), text_color="#a6adc8",
        )
        subtitle.grid(row=row, column=0, sticky="w", padx=20, pady=(0, 8))
        row += 1

        # File grid (thumbnail previews)
        self.file_grid = FileGrid(
            self, on_add_clicked=self._add_files,
            on_change=self._update_summary,
        )
        self.file_grid.grid(row=row, column=0, sticky="nsew", padx=16, pady=4)
        self.grid_rowconfigure(row, weight=1)
        row += 1

        # Summary + Clear row
        summary_frame = ctk.CTkFrame(self, fg_color="transparent")
        summary_frame.grid(row=row, column=0, sticky="ew", padx=20, pady=(4, 2))
        summary_frame.grid_columnconfigure(0, weight=1)
        row += 1

        self.lbl_summary = ctk.CTkLabel(
            summary_frame, text="No files added",
            font=ctk.CTkFont(size=12), text_color="#a6adc8", anchor="w",
        )
        self.lbl_summary.grid(row=0, column=0, sticky="w")

        self.btn_clear = ctk.CTkButton(
            summary_frame, text="Clear All", width=80, height=28,
            font=ctk.CTkFont(size=11),
            fg_color="#585b70", hover_color="#6c7086",
            command=self._clear_all,
        )
        self.btn_clear.grid(row=0, column=1, padx=(8, 0))

        # --- Settings panel ---
        settings = ctk.CTkFrame(self, fg_color="#252535", corner_radius=10)
        settings.grid(row=row, column=0, sticky="ew", padx=16, pady=(6, 4))
        settings.grid_columnconfigure(1, weight=1)
        row += 1

        # Output name
        ctk.CTkLabel(settings, text="Output name:", font=ctk.CTkFont(size=13)).grid(
            row=0, column=0, padx=(14, 8), pady=(10, 4), sticky="w")
        self.var_output_name = ctk.StringVar(value="combined")
        self.entry_output_name = ctk.CTkEntry(
            settings, textvariable=self.var_output_name,
            placeholder_text="e.g. Chapter8, Homework3...",
        )
        self.entry_output_name.grid(row=0, column=1, columnspan=3, padx=(0, 14),
                                     pady=(10, 4), sticky="ew")

        # Max words + Output directory on same row
        ctk.CTkLabel(settings, text="Max words:", font=ctk.CTkFont(size=13)).grid(
            row=1, column=0, padx=(14, 8), pady=(4, 10), sticky="w")
        self.var_max_words = ctk.StringVar(value="50000")
        self.entry_max_words = ctk.CTkEntry(
            settings, width=90, textvariable=self.var_max_words,
        )
        self.entry_max_words.grid(row=1, column=1, padx=(0, 16), pady=(4, 10), sticky="w")

        ctk.CTkLabel(settings, text="Output to:", font=ctk.CTkFont(size=13)).grid(
            row=1, column=2, padx=(0, 8), pady=(4, 10), sticky="w")
        dir_inner = ctk.CTkFrame(settings, fg_color="transparent")
        dir_inner.grid(row=1, column=3, padx=(0, 14), pady=(4, 10), sticky="ew")
        dir_inner.grid_columnconfigure(0, weight=1)
        settings.grid_columnconfigure(3, weight=1)

        self.var_output_dir = ctk.StringVar()
        self.entry_output_dir = ctk.CTkEntry(
            dir_inner, textvariable=self.var_output_dir,
            state="readonly", fg_color="#313244",
        )
        self.entry_output_dir.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(
            dir_inner, text="Browse", width=70, height=28,
            command=self._browse_output,
        ).grid(row=0, column=1)

        # Progress
        self.progress_bar = ctk.CTkProgressBar(self, height=6)
        self.progress_bar.grid(row=row, column=0, sticky="ew", padx=20, pady=(6, 0))
        self.progress_bar.set(0)
        self.progress_bar.grid_remove()
        row += 1

        self.lbl_status = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=11), text_color="#a6adc8",
        )
        self.lbl_status.grid(row=row, column=0, sticky="w", padx=20)
        row += 1

        # Combine button
        self.btn_combine = ctk.CTkButton(
            self, text="Combine Documents", width=220, height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=10,
            command=self._start_combine,
        )
        self.btn_combine.grid(row=row, column=0, pady=(8, 14))

    # --- Settings persistence ---

    def _load_settings(self):
        output_dir = get_setting("combiner_output_dir")
        if output_dir:
            self.var_output_dir.set(output_dir)
        max_words = get_setting("combiner_max_words")
        if max_words:
            self.var_max_words.set(max_words)

        # Auto-save on change
        self.var_output_dir.trace_add("write", lambda *_: save_setting("combiner_output_dir", self.var_output_dir.get()))
        self.var_max_words.trace_add("write", lambda *_: save_setting("combiner_max_words", self.var_max_words.get()))

    # --- Actions ---

    def _add_files(self):
        files = filedialog.askopenfilenames(
            title="Select Documents", filetypes=SUPPORTED_FILETYPES,
        )
        if not files:
            return
        # Generate thumbnails and add to grid
        entries = []
        for path in files:
            thumb, info, pages, words = generate_doc_thumbnail(path)
            self._total_pages += pages
            self._total_words += words
            entries.append((path, thumb, info))
        self.file_grid.add_files_with_thumbs(entries)

    def _clear_all(self):
        self.file_grid.clear_all()
        self._total_pages = 0
        self._total_words = 0

    def _browse_output(self):
        directory = filedialog.askdirectory(title="Select Output Directory")
        if directory:
            self.var_output_dir.set(directory)

    def _update_summary(self):
        count = self.file_grid.get_count()
        if count == 0:
            self.lbl_summary.configure(text="No files added")
            self._total_pages = 0
            self._total_words = 0
        else:
            # Recalculate from scratch when files are removed
            # (simpler than tracking per-card values)
            self._recalculate_stats()
            w = f"{self._total_words:,}"
            self.lbl_summary.configure(
                text=f"{count} file{'s' if count != 1 else ''}"
                     f"  ·  {self._total_pages} page{'s' if self._total_pages != 1 else ''}"
                     f"  ·  ~{w} words"
            )

    def _recalculate_stats(self):
        """Recalculate page/word totals from current files."""
        import fitz
        self._total_pages = 0
        self._total_words = 0
        for path in self.file_grid.get_file_paths():
            ext = os.path.splitext(path)[1].lower()
            if ext == '.pdf':
                try:
                    doc = fitz.open(path)
                    self._total_pages += doc.page_count
                    for p in doc:
                        self._total_words += len(p.get_text().split())
                    doc.close()
                except Exception:
                    pass
            else:
                self._total_pages += 1
                try:
                    with open(path, 'r', encoding='utf-8', errors='replace') as f:
                        self._total_words += len(f.read().split())
                except Exception:
                    pass

    def _start_combine(self):
        file_paths = self.file_grid.get_file_paths()
        if not file_paths:
            messagebox.showwarning("No Files", "Please add files to combine.")
            return

        output_dir = self.var_output_dir.get()
        if not output_dir:
            messagebox.showwarning("No Output", "Please select an output directory.")
            return

        base_name = self.var_output_name.get().strip()
        if not base_name:
            messagebox.showwarning("No Name", "Please enter an output name.")
            return
        base_name = "".join(c for c in base_name if c not in r'\/:*?"<>|')
        if not base_name:
            messagebox.showwarning("Invalid Name", "Output name has only invalid characters.")
            return

        try:
            max_words = int(self.var_max_words.get())
            if max_words < 100:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid", "Max words must be a number >= 100.")
            return

        self.btn_combine.configure(state="disabled")
        self.progress_bar.grid()
        self.progress_bar.set(0)
        self.lbl_status.configure(text="Starting...")

        self._worker_thread = threading.Thread(
            target=self._run_combine,
            args=(file_paths, max_words, output_dir, base_name),
            daemon=True,
        )
        self._worker_thread.start()

    def _run_combine(self, file_paths, max_words, output_dir, base_name):
        try:
            from src.core.combiner import DocumentCombiner

            combiner = DocumentCombiner(
                max_words=max_words, output_dir=output_dir, base_name=base_name,
            )

            def on_progress(pct, msg):
                self.after(0, lambda p=pct, m=msg: self._update_progress(p, m))

            results = combiner.combine(file_paths, progress_callback=on_progress)
            self.after(0, lambda: self._on_finished(results))
        except Exception as e:
            import traceback
            err_msg = str(e)
            full_trace = traceback.format_exc()
            print(f"\n[ERROR] Combining failed:\n{full_trace}", flush=True)
            self.after(0, lambda: self._on_error(err_msg))

    def _update_progress(self, pct: int, msg: str):
        self.progress_bar.set(pct / 100)
        self.lbl_status.configure(text=msg)

    def _on_finished(self, output_paths: list):
        try:
            self.btn_combine.configure(state="normal")
            self.progress_bar.set(1.0)
            if not output_paths:
                self.lbl_status.configure(text="No output files created.")
                return
            names = ", ".join(os.path.basename(p) for p in output_paths)
            self.lbl_status.configure(text=f"Done! Created: {names}")
            folder = os.path.dirname(output_paths[0])
            if folder and os.path.isdir(folder):
                if sys.platform == "win32":
                    os.startfile(folder)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", folder])
                else:
                    subprocess.Popen(["xdg-open", folder])
        except Exception as e:
            self._on_error(f"Finished but failed to open folder: {e}")

    def _on_error(self, error_msg: str):
        self.btn_combine.configure(state="normal")
        self.progress_bar.grid_remove()
        self.lbl_status.configure(text=f"Error: {error_msg}")
        main_window = self.winfo_toplevel()
        if hasattr(main_window, '_log_visible') and not main_window._log_visible:
            main_window._toggle_log()
        messagebox.showerror("Error", f"An error occurred:\n\n{error_msg}\n\nSee the log panel for details.")
