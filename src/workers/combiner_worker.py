from typing import List
from PyQt6.QtCore import QThread, pyqtSignal

from src.core.combiner import DocumentCombiner


class CombinerWorker(QThread):
    progress = pyqtSignal(int, str)  # (percentage, status_message)
    finished = pyqtSignal(list)       # list of output file paths
    error = pyqtSignal(str)           # error message

    def __init__(
        self,
        file_paths: List[str],
        max_words: int,
        output_dir: str,
        folder_name: str | None = None,
    ):
        super().__init__()
        self.file_paths = file_paths
        self.max_words = max_words
        self.output_dir = output_dir
        self.folder_name = folder_name

    def run(self):
        try:
            combiner = DocumentCombiner(
                max_words=self.max_words,
                output_dir=self.output_dir,
                folder_name=self.folder_name,
            )
            results = combiner.combine(
                self.file_paths,
                progress_callback=self._on_progress,
            )
            self.finished.emit(results)
        except Exception as e:
            self.error.emit(str(e))

    def _on_progress(self, pct: int, msg: str):
        self.progress.emit(pct, msg)
