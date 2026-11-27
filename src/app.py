from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from config.config import Config
from hooks.events import EventHandler
from hooks.keyboard_manager import KeyboardManager
from hooks.window_detector import is_own_window_active
from services.snippet_service import SnippetService
from ui.main_window import MainWindow
from utils.shortcuts import shortcut_modifier_bits


class SnippinApplication:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.config_manager = Config()
        self.config = self.config_manager.load_config()
        self.snippet_service = SnippetService(self.config)

        self.event_handler = EventHandler(
            root=self.root,
            get_commands=lambda: self.snippet_service.commands,
            is_own_window_active=is_own_window_active,
            get_shortcut=lambda: self.config["trigger_key_name"],
        )
        self.keyboard_manager = KeyboardManager(
            on_key_event=self.event_handler.on_key_event,
            on_trigger=self.event_handler.on_trigger,
        )
        self.main_window = MainWindow(
            root=self.root,
            config=self.config,
            snippet_service=self.snippet_service,
            on_config_changed=self.save_config,
            on_shortcut_changed=self.update_shortcut,
        )

        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.install_keyboard()

    def save_config(self) -> None:
        self.config_manager.save_config(self.config)

    def install_keyboard(self) -> None:
        shortcut = self.config["trigger_key_name"]
        try:
            self.keyboard_manager.install(shortcut)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(
                "Snippin",
                "No se pudo activar el teclado global.\n"
                "Comprueba las dependencias y los permisos de Windows.\n\n"
                f"Detalle: {exc}",
                parent=self.root,
            )

    def update_shortcut(self, shortcut: str) -> None:
        self.config["trigger_key_name"] = shortcut.upper().replace("+", " + ")
        self.config["trigger_key"] = shortcut.split("+")[-1]
        self.config["trigger_modifiers"] = shortcut_modifier_bits(shortcut)
        self.event_handler.buffer = ""
        self.save_config()
        self.install_keyboard()

    def close(self) -> None:
        self.keyboard_manager.close()
        self.root.destroy()
