import sys
import customtkinter as ctk

from .combiner_tab import CombinerTab
from .transcriber_tab import TranscriberTab


class TextRedirector:
    """Redirects stdout/stderr to a CTkTextbox widget."""

    def __init__(self, widget: ctk.CTkTextbox, tag: str = ""):
        self.widget = widget
        self.tag = tag
        self._original = None

    def write(self, text: str):
        if not text:
            return
        # Write to original stream too (for debugging)
        if self._original:
            try:
                self._original.write(text)
                self._original.flush()
            except Exception:
                pass
        # Schedule write on main thread
        try:
            self.widget.after(0, self._append, text)
        except Exception:
            pass

    def _append(self, text: str):
        try:
            self.widget.configure(state="normal")
            self.widget.insert("end", text)
            self.widget.see("end")
            self.widget.configure(state="disabled")
        except Exception:
            pass

    def flush(self):
        if self._original:
            try:
                self._original.flush()
            except Exception:
                pass


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Combinator & Transcriber")
        self.geometry("920x720")
        self.minsize(800, 600)

        # Center on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth() - 920) // 2
        y = (self.winfo_screenheight() - 720) // 2
        self.geometry(f"920x720+{x}+{y}")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Tabview
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 4))

        # Add tabs
        tab_combiner = self.tabview.add("  Document Combiner  ")
        tab_transcriber = self.tabview.add("  Audio Transcriber  ")

        tab_combiner.grid_columnconfigure(0, weight=1)
        tab_combiner.grid_rowconfigure(0, weight=1)
        tab_transcriber.grid_columnconfigure(0, weight=1)
        tab_transcriber.grid_rowconfigure(0, weight=1)

        self.combiner_tab = CombinerTab(tab_combiner, fg_color="transparent")
        self.combiner_tab.grid(row=0, column=0, sticky="nsew")

        self.transcriber_tab = TranscriberTab(tab_transcriber, fg_color="transparent")
        self.transcriber_tab.grid(row=0, column=0, sticky="nsew")

        # --- Log panel (collapsible) ---
        self._log_visible = False

        log_header = ctk.CTkFrame(self, fg_color="transparent", height=28)
        log_header.grid(row=1, column=0, sticky="ew", padx=10, pady=0)
        log_header.grid_columnconfigure(0, weight=1)

        self.btn_toggle_log = ctk.CTkButton(
            log_header, text="Show Log", width=90, height=24,
            font=ctk.CTkFont(size=11),
            fg_color="#313244", hover_color="#45475a",
            command=self._toggle_log,
        )
        self.btn_toggle_log.grid(row=0, column=0, sticky="e")

        self.log_text = ctk.CTkTextbox(
            self, height=130, state="disabled",
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#1a1a2a", text_color="#a6adc8",
            corner_radius=8,
        )
        # Hidden by default
        self.log_text.grid(row=2, column=0, sticky="ew", padx=10, pady=(2, 8))
        self.log_text.grid_remove()

        # Redirect stdout and stderr to log panel
        self._setup_redirects()

    def _setup_redirects(self):
        stdout_redirector = TextRedirector(self.log_text, "stdout")
        stderr_redirector = TextRedirector(self.log_text, "stderr")

        stdout_redirector._original = sys.stdout
        stderr_redirector._original = sys.stderr

        sys.stdout = stdout_redirector
        sys.stderr = stderr_redirector

    def _toggle_log(self):
        self._log_visible = not self._log_visible
        if self._log_visible:
            self.log_text.grid()
            self.btn_toggle_log.configure(text="Hide Log")
        else:
            self.log_text.grid_remove()
            self.btn_toggle_log.configure(text="Show Log")
