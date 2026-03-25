import customtkinter as ctk

from .gui.main_window import MainWindow
from .gui.styles import APPEARANCE_MODE, COLOR_THEME


def create_app() -> MainWindow:
    ctk.set_appearance_mode(APPEARANCE_MODE)
    ctk.set_default_color_theme(COLOR_THEME)
    window = MainWindow()
    return window
