"""Reusable UI widgets: FileCard, AddCard, FileGrid."""

import os
from typing import Callable

import customtkinter as ctk
from customtkinter import CTkImage


CARD_W = 145
CARD_H = 210
COLS = 5


class FileCard(ctk.CTkFrame):
    """A card showing a file thumbnail, name, and info with a remove button."""

    def __init__(self, master, file_path: str, thumbnail: CTkImage,
                 info_text: str, on_remove: Callable):
        super().__init__(master, width=CARD_W, height=CARD_H,
                         corner_radius=10, border_width=1,
                         border_color="#3b3d52", fg_color="#2a2a3d")
        self.grid_propagate(False)
        self.pack_propagate(False)
        self.file_path = file_path

        # Thumbnail image
        self.img_label = ctk.CTkLabel(self, image=thumbnail, text="")
        self.img_label.place(relx=0.5, y=10, anchor="n")

        # Remove button (top-right corner)
        self.btn_remove = ctk.CTkButton(
            self, text="x", width=22, height=22, corner_radius=11,
            fg_color="#f38ba8", hover_color="#eba0ac", text_color="#1e1e2e",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda: on_remove(self),
        )
        self.btn_remove.place(x=CARD_W - 12, y=6, anchor="ne")

        # Filename (truncated)
        name = os.path.basename(file_path)
        display_name = name if len(name) <= 18 else name[:15] + "..."
        self.name_label = ctk.CTkLabel(
            self, text=display_name,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#cdd6f4",
        )
        self.name_label.place(relx=0.5, y=CARD_H - 34, anchor="center")

        # Info line (pages, size)
        self.info_label = ctk.CTkLabel(
            self, text=info_text,
            font=ctk.CTkFont(size=10),
            text_color="#a6adc8",
        )
        self.info_label.place(relx=0.5, y=CARD_H - 16, anchor="center")

        # Hover effect
        self.bind("<Enter>", lambda e: self.configure(border_color="#cba6f7"))
        self.bind("<Leave>", lambda e: self.configure(border_color="#3b3d52"))


class AddCard(ctk.CTkFrame):
    """A '+' card that opens the file dialog when clicked."""

    def __init__(self, master, on_click: Callable):
        super().__init__(master, width=CARD_W, height=CARD_H,
                         corner_radius=10, border_width=2,
                         border_color="#45475a", fg_color="#252535",
                         cursor="hand2")
        self.grid_propagate(False)
        self.pack_propagate(False)
        self._on_click = on_click

        self.plus_label = ctk.CTkLabel(
            self, text="+",
            font=ctk.CTkFont(size=44, weight="bold"),
            text_color="#585b70",
        )
        self.plus_label.place(relx=0.5, rely=0.38, anchor="center")

        self.text_label = ctk.CTkLabel(
            self, text="Add Files",
            font=ctk.CTkFont(size=12),
            text_color="#585b70",
        )
        self.text_label.place(relx=0.5, rely=0.62, anchor="center")

        # Bind click to all sub-widgets
        for w in [self, self.plus_label, self.text_label]:
            w.bind("<Button-1>", lambda e: self._on_click())

        # Hover
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))

    def _hover(self, enter: bool):
        color = "#cba6f7" if enter else "#45475a"
        text_color = "#cba6f7" if enter else "#585b70"
        self.configure(border_color=color)
        self.plus_label.configure(text_color=text_color)
        self.text_label.configure(text_color=text_color)


class FileGrid(ctk.CTkScrollableFrame):
    """A scrollable grid of FileCards with an Add button at the end."""

    def __init__(self, master, on_add_clicked: Callable,
                 on_change: Callable | None = None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._cards: list[FileCard] = []
        self._on_add = on_add_clicked
        self._on_change = on_change

        # Configure grid columns
        for col in range(COLS):
            self.grid_columnconfigure(col, weight=1)

        self._add_card = AddCard(self, on_click=on_add_clicked)
        self._relayout()

    def add_files_with_thumbs(self, entries: list[tuple[str, CTkImage, str]]):
        """Add files with pre-generated thumbnails. Each entry is (path, thumbnail, info)."""
        for path, thumb, info in entries:
            if any(c.file_path == path for c in self._cards):
                continue
            card = FileCard(self, path, thumb, info, on_remove=self._remove_card)
            self._cards.append(card)
        self._relayout()
        if self._on_change:
            self._on_change()

    def get_file_paths(self) -> list[str]:
        return [c.file_path for c in self._cards]

    def get_count(self) -> int:
        return len(self._cards)

    def clear_all(self):
        for card in self._cards:
            card.destroy()
        self._cards.clear()
        self._relayout()
        if self._on_change:
            self._on_change()

    def _remove_card(self, card: FileCard):
        self._cards.remove(card)
        card.destroy()
        self._relayout()
        if self._on_change:
            self._on_change()

    def _relayout(self):
        # Ungrid everything
        for widget in self.winfo_children():
            widget.grid_forget()

        # Place file cards
        for i, card in enumerate(self._cards):
            r, c = divmod(i, COLS)
            card.grid(row=r, column=c, padx=6, pady=6, sticky="n")

        # Place add card after the last file card
        idx = len(self._cards)
        r, c = divmod(idx, COLS)
        self._add_card.grid(row=r, column=c, padx=6, pady=6, sticky="n")
