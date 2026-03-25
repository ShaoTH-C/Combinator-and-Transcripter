import os
import subprocess
import sys
import threading
from tkinter import filedialog, messagebox

import customtkinter as ctk

from .widgets import FileGrid
from .thumbnails import generate_audio_thumbnail
from src.core.settings import get as get_setting, save as save_setting


AUDIO_FILETYPES = [
    ("Audio Files", "*.mp3 *.wav *.m4a *.flac *.ogg *.wma *.aac"),
    ("MP3", "*.mp3"),
    ("WAV", "*.wav"),
    ("All Files", "*.*"),
]

MODEL_INFO = {
    "tiny": "~75 MB  -  fastest, lower accuracy",
    "base": "~140 MB  -  fast, decent accuracy",
    "small": "~460 MB  -  balanced speed/accuracy",
    "medium": "~1.5 GB  -  good accuracy",
    "large-v3": "~3 GB  -  best accuracy (recommended)",
}


class TranscriberTab(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._worker_thread = None
        self._setup_ui()
        self._load_settings()

    def _setup_ui(self):
        self.grid_columnconfigure(0, weight=1)

        row = 0

        # Title
        title = ctk.CTkLabel(
            self, text="Audio Transcriber",
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        title.grid(row=row, column=0, sticky="w", padx=20, pady=(16, 0))
        row += 1

        subtitle = ctk.CTkLabel(
            self, text="Transcribe audio files using Whisper AI  -  outputs text and PDF",
            font=ctk.CTkFont(size=12), text_color="#a6adc8",
        )
        subtitle.grid(row=row, column=0, sticky="w", padx=20, pady=(0, 8))
        row += 1

        # File grid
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
            command=lambda: self.file_grid.clear_all(),
        )
        self.btn_clear.grid(row=0, column=1, padx=(8, 0))

        # --- Settings panel ---
        settings = ctk.CTkFrame(self, fg_color="#252535", corner_radius=10)
        settings.grid(row=row, column=0, sticky="ew", padx=16, pady=(6, 4))
        settings.grid_columnconfigure(3, weight=1)
        row += 1

        # Whisper model
        ctk.CTkLabel(settings, text="Whisper model:", font=ctk.CTkFont(size=13)).grid(
            row=0, column=0, padx=(14, 8), pady=10, sticky="w")
        self.var_model = ctk.StringVar(value="medium")
        self.combo_model = ctk.CTkComboBox(
            settings, values=list(MODEL_INFO.keys()),
            variable=self.var_model, width=130,
            command=self._update_model_info,
        )
        self.combo_model.grid(row=0, column=1, padx=(0, 12), pady=10)

        self.lbl_model_info = ctk.CTkLabel(
            settings, text=MODEL_INFO["medium"],
            font=ctk.CTkFont(size=11), text_color="#a6adc8",
        )
        self.lbl_model_info.grid(row=0, column=2, pady=10, sticky="w")

        # Model storage location
        ctk.CTkLabel(settings, text="Model location:", font=ctk.CTkFont(size=13)).grid(
            row=1, column=0, padx=(14, 8), pady=(4, 4), sticky="w")
        model_dir_inner = ctk.CTkFrame(settings, fg_color="transparent")
        model_dir_inner.grid(row=1, column=1, columnspan=3, padx=(0, 14), pady=(4, 4), sticky="ew")
        model_dir_inner.grid_columnconfigure(0, weight=1)

        default_cache = os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub")
        self.var_model_dir = ctk.StringVar(value=default_cache)
        self.entry_model_dir = ctk.CTkEntry(
            model_dir_inner, textvariable=self.var_model_dir,
            fg_color="#313244",
        )
        self.entry_model_dir.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ctk.CTkButton(
            model_dir_inner, text="Browse", width=70, height=28,
            command=self._browse_model_dir,
        ).grid(row=0, column=1)

        # Output name
        ctk.CTkLabel(settings, text="Output name:", font=ctk.CTkFont(size=13)).grid(
            row=2, column=0, padx=(14, 8), pady=(4, 4), sticky="w")
        self.var_output_name = ctk.StringVar(value="transcript")
        self.entry_output_name = ctk.CTkEntry(
            settings, textvariable=self.var_output_name,
            placeholder_text="e.g. Lecture1, Interview...",
        )
        self.entry_output_name.grid(row=2, column=1, columnspan=3, padx=(0, 14),
                                     pady=(4, 4), sticky="ew")

        # Output directory
        ctk.CTkLabel(settings, text="Output to:", font=ctk.CTkFont(size=13)).grid(
            row=3, column=0, padx=(14, 8), pady=(4, 10), sticky="w")
        dir_inner = ctk.CTkFrame(settings, fg_color="transparent")
        dir_inner.grid(row=3, column=1, columnspan=3, padx=(0, 14), pady=(4, 10), sticky="ew")
        dir_inner.grid_columnconfigure(0, weight=1)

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

        # Transcribe button
        self.btn_transcribe = ctk.CTkButton(
            self, text="Transcribe Audio", width=220, height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=10,
            command=self._start_transcribe,
        )
        self.btn_transcribe.grid(row=row, column=0, pady=(8, 14))

    # --- Settings persistence ---

    def _load_settings(self):
        output_dir = get_setting("transcriber_output_dir")
        if output_dir:
            self.var_output_dir.set(output_dir)
        model = get_setting("transcriber_model")
        if model:
            self.var_model.set(model)
            self._update_model_info(model)
        model_dir = get_setting("transcriber_model_dir")
        if model_dir:
            self.var_model_dir.set(model_dir)

        # Auto-save on change
        self.var_output_dir.trace_add("write", lambda *_: save_setting("transcriber_output_dir", self.var_output_dir.get()))
        self.var_model.trace_add("write", lambda *_: save_setting("transcriber_model", self.var_model.get()))
        self.var_model_dir.trace_add("write", lambda *_: save_setting("transcriber_model_dir", self.var_model_dir.get()))

    # --- Actions ---

    def _update_model_info(self, model: str):
        self.lbl_model_info.configure(text=MODEL_INFO.get(model, ""))

    def _add_files(self):
        files = filedialog.askopenfilenames(
            title="Select Audio Files", filetypes=AUDIO_FILETYPES,
        )
        if not files:
            return
        entries = []
        for path in files:
            thumb, info = generate_audio_thumbnail(path)
            entries.append((path, thumb, info))
        self.file_grid.add_files_with_thumbs(entries)

    def _update_summary(self):
        count = self.file_grid.get_count()
        if count == 0:
            self.lbl_summary.configure(text="No files added")
        else:
            self.lbl_summary.configure(
                text=f"{count} file{'s' if count != 1 else ''} selected"
            )

    def _browse_model_dir(self):
        directory = filedialog.askdirectory(title="Select Model Storage Location")
        if directory:
            self.var_model_dir.set(directory)

    def _browse_output(self):
        directory = filedialog.askdirectory(title="Select Output Directory")
        if directory:
            self.var_output_dir.set(directory)

    def _start_transcribe(self):
        file_paths = self.file_grid.get_file_paths()
        if not file_paths:
            messagebox.showwarning("No Files", "Please add audio files to transcribe.")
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

        # Check faster-whisper is installed before starting
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            messagebox.showerror(
                "Missing Package",
                "faster-whisper is not installed.\n\n"
                "Run this in your terminal:\n"
                "  pip install faster-whisper",
            )
            return

        self.btn_transcribe.configure(state="disabled")
        self.progress_bar.grid()
        self.progress_bar.set(0)
        self.lbl_status.configure(text="Loading model...")

        folder_name = base_name
        model_size = self.var_model.get()
        model_dir = self.var_model_dir.get().strip() or None

        self._worker_thread = threading.Thread(
            target=self._run_transcribe,
            args=(file_paths, output_dir, folder_name, model_size, model_dir),
            daemon=True,
        )
        self._worker_thread.start()

    def _run_transcribe(self, file_paths, output_dir, folder_name, model_size, model_dir):
        try:
            from src.core.transcriber import AudioTranscriber

            transcriber = AudioTranscriber(model_size=model_size, download_root=model_dir)

            def on_progress(pct, msg):
                self.after(0, lambda p=pct, m=msg: self._update_progress(p, m))

            result = transcriber.transcribe_files(
                file_paths, output_dir, folder_name,
                progress_callback=on_progress,
            )
            self.after(0, lambda: self._on_finished(result))
        except Exception as e:
            import traceback
            err_msg = str(e)
            full_trace = traceback.format_exc()
            print(f"\n[ERROR] Transcription failed:\n{full_trace}", flush=True)
            self.after(0, lambda: self._on_error(err_msg))

    def _update_progress(self, pct: int, msg: str):
        self.progress_bar.set(pct / 100)
        self.lbl_status.configure(text=msg)

    def _on_finished(self, output_folder: str):
        try:
            self.btn_transcribe.configure(state="normal")
            self.progress_bar.set(1.0)
            self.lbl_status.configure(text=f"Done! Saved to: {output_folder}")
            if output_folder and os.path.isdir(output_folder):
                if sys.platform == "win32":
                    os.startfile(output_folder)
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", output_folder])
                else:
                    subprocess.Popen(["xdg-open", output_folder])
        except Exception as e:
            self._on_error(f"Finished but failed to open folder: {e}")

    def _on_error(self, error_msg: str):
        self.btn_transcribe.configure(state="normal")
        self.progress_bar.grid_remove()
        self.lbl_status.configure(text=f"Error: {error_msg}")
        # Auto-show log panel so user can see full traceback
        main_window = self.winfo_toplevel()
        if hasattr(main_window, '_log_visible') and not main_window._log_visible:
            main_window._toggle_log()
        messagebox.showerror("Error", f"An error occurred:\n\n{error_msg}\n\nSee the log panel for details.")
