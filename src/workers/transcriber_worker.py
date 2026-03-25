from typing import List
from PyQt6.QtCore import QThread, pyqtSignal


class TranscriberWorker(QThread):
    progress = pyqtSignal(int, str)   # (percentage, status_message)
    finished = pyqtSignal(str)         # output folder path
    error = pyqtSignal(str)            # error message

    def __init__(
        self,
        file_paths: List[str],
        output_dir: str,
        folder_name: str,
        model_size: str = "large-v3",
    ):
        super().__init__()
        self.file_paths = file_paths
        self.output_dir = output_dir
        self.folder_name = folder_name
        self.model_size = model_size

    def run(self):
        try:
            from src.core.transcriber import AudioTranscriber

            transcriber = AudioTranscriber(model_size=self.model_size)

            self.progress.emit(0, f"Loading Whisper model ({self.model_size})...")
            # Model loads lazily on first transcribe call

            result = transcriber.transcribe_files(
                self.file_paths,
                self.output_dir,
                self.folder_name,
                progress_callback=self._on_progress,
            )
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))

    def _on_progress(self, pct: int, msg: str):
        self.progress.emit(pct, msg)
