"""Diálogo para grabar y guardar la combinación activadora."""
from __future__ import annotations

import re
import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox

from ui.theme import BG, FG, INPUT, MUTED, PURPLE_DARK, make_button
from utils.shortcuts import display_shortcut


class SettingsDialog:
    def __init__(
        self,
        parent: tk.Misc,
        current_shortcut: str,
        on_save: Callable[[str], None],
    ) -> None:
        self.parent = parent
        self.current_shortcut = current_shortcut
        self.on_save = on_save
        self.shortcut: str | None = None
        self.recording = False
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("Configuración de activación")
        self.dialog.geometry("460x290")
        self.dialog.resizable(False, False)
        self.dialog.configure(bg=BG)
        self.dialog.transient(parent)
        self.dialog.grab_set()

        tk.Label(
            self.dialog,
            text="Pulsa 'Grabar' y presiona la combinación deseada:",
            bg=BG,
            fg=FG,
        ).pack(anchor="w", padx=20, pady=(22, 12))

        self.display_var = tk.StringVar(value=display_shortcut(current_shortcut))
        display = tk.Entry(
            self.dialog,
            textvariable=self.display_var,
            state="readonly",
            readonlybackground=INPUT,
            fg=FG,
            relief="flat",
            justify="center",
        )
        display.pack(fill="x", padx=20, ipady=8)

        make_button(
            self.dialog,
            "Grabar combinación",
            self.start_recording,
            color=PURPLE_DARK,
        ).pack(fill="x", padx=20, pady=14)
        make_button(
            self.dialog,
            "Guardar cambios",
            self.save,
            color=PURPLE_DARK,
        ).pack(fill="x", padx=20, pady=(0, 12))

        # El bind del Toplevel recibe las teclas de sus controles hijos sin
        # instalar un bind_all global que pueda interferir con otras ventanas.
        self.dialog.bind("<KeyPress>", self.capture, add="+")
        self.dialog.protocol("WM_DELETE_WINDOW", self.dialog.destroy)

    def start_recording(self) -> None:
        self.recording = True
        self.shortcut = None
        self.display_var.set("Presiona tu combinación... (Esc cancela)")
        self.dialog.focus_force()

    def capture(self, event: tk.Event) -> str | None:
        if not self.recording:
            return None
        if event.keysym == "Escape":
            self.recording = False
            self.display_var.set(display_shortcut(self.current_shortcut))
            return "break"

        modifiers: list[str] = []
        if event.state & 0x0004:
            modifiers.append("ctrl")
        if event.state & 0x0008:
            modifiers.append("alt")
        if event.state & 0x0001:
            modifiers.append("shift")
        if event.state & 0x20000:
            modifiers.append("windows")

        key = event.keysym
        if key in {
            "Control_L", "Control_R", "Alt_L", "Alt_R",
            "Shift_L", "Shift_R", "Meta_L", "Meta_R",
        }:
            return "break"

        if (
            not modifiers
            and key.lower() != "tab"
            and not re.fullmatch(r"F([1-9]|1[0-9]|2[0-4])", key, re.IGNORECASE)
        ):
            self.display_var.set("Usa Ctrl/Alt/Shift/Win o TAB/F1-F24")
            return "break"

        key_names = {"Prior": "page up", "Next": "page down", "space": "space"}
        normalized_key = key_names.get(key, key.lower())
        self.shortcut = "+".join([*modifiers, normalized_key])
        self.display_var.set(display_shortcut(self.shortcut))
        self.recording = False
        return "break"

    def save(self) -> None:
        if self.recording:
            return
        if not self.shortcut:
            messagebox.showinfo(
                "Snippin",
                "No se ha grabado una combinación nueva.",
                parent=self.dialog,
            )
            return
        self.on_save(self.shortcut)
        self.dialog.destroy()
