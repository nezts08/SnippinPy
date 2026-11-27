"""Paleta de colores y controles reutilizables de la interfaz."""
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable

BG = "#0b0b14"
PANEL = "#141421"
PANEL_ALT = "#191827"
INPUT = "#201e30"
INPUT_HOVER = "#29253d"
FG = "#f4f1ff"
MUTED = "#a7a1bd"
PURPLE = "#8b5cf6"
PURPLE_LIGHT = "#a78bfa"
PURPLE_DARK = "#6336c9"
BORDER = "#302a46"
RED = "#ef476f"
RED_DARK = "#c9365a"
GREEN = "#43c59e"


def make_button(
    parent: tk.Widget,
    label: str,
    command: Callable[[], None],
    color: str = INPUT,
    width: int | None = None,
) -> tk.Button:
    is_danger = color in (RED, RED_DARK)
    hover_color = RED if is_danger else (
        PURPLE if color in (PURPLE_DARK, PURPLE) else INPUT_HOVER
    )
    button = tk.Button(
        parent,
        text=label,
        command=command,
        bg=color,
        fg="white",
        activebackground=hover_color,
        activeforeground="white",
        relief="flat",
        bd=0,
        cursor="hand2",
        font=("Segoe UI", 9, "bold"),
        padx=15,
        pady=9,
        width=width,
        highlightthickness=0,
    )
    button.bind("<Enter>", lambda _event: button.configure(bg=hover_color))
    button.bind("<Leave>", lambda _event: button.configure(bg=color))
    return button
