from __future__ import annotations

import time
from collections.abc import Callable
from tkinter import TclError, messagebox
from typing import Protocol

import keyboard
import pyperclip


class KeyboardEventLike(Protocol):
    event_type: str
    name: str | None


class EventHandler:
    def __init__(
        self,
        root,
        get_commands: Callable[[], dict[str, str]],
        is_own_window_active: Callable[[], bool],
        get_shortcut: Callable[[], str],
    ) -> None:
        self.root = root
        self.get_commands = get_commands
        self.is_own_window_active = is_own_window_active
        self.get_shortcut = get_shortcut
        self.buffer = ""
        self.is_expanding = False
        self.expansion_pending = False

    def _is_configured_trigger_key(self, name: str) -> bool:
        shortcut = self.get_shortcut().lower().replace(" ", "")
        parts = [part for part in shortcut.split("+") if part]
        if not parts or name != parts[-1]:
            return False
        try:
            return all(keyboard.is_pressed(modifier) for modifier in parts[:-1])
        except (KeyError, ValueError):
            return False

    def on_key_event(self, event: KeyboardEventLike) -> None:
        if event.event_type != "down":
            return
        if self.is_expanding or self.expansion_pending:
            return
        if self.is_own_window_active():
            self.buffer = ""
            return

        name = (event.name or "").lower()
        if name in {
            "shift",
            "left shift",
            "right shift",
            "ctrl",
            "left ctrl",
            "right ctrl",
            "alt",
            "left alt",
            "right alt",
            "windows",
            "left windows",
            "right windows",
        }:
            return

        if self._is_configured_trigger_key(name):
            return

        if name == "backspace":
            self.buffer = self.buffer[:-1]
        elif name in {"space", "enter", "tab"}:
            self.buffer = ""
        elif len(name) == 1 and name.isascii() and name.isalnum():
            self.buffer = (self.buffer + name.lower())[-100:]
        else:
            self.buffer = ""

    def on_trigger(self) -> None:
        if self.is_own_window_active():
            self.buffer = ""
            return
        if self.is_expanding or self.expansion_pending:
            return

        word = self.buffer.lower()
        self.buffer = ""
        if not word:
            return

        expanded = self.get_commands().get(word)
        if expanded is None:
            return

        self.expansion_pending = True
        try:
            self.root.after(0, self.expand_text, word, expanded)
        except TclError:
            self.expansion_pending = False

    def expand_text(self, word: str, expanded: str) -> None:
        if self.is_expanding:
            self.expansion_pending = False
            return

        self.is_expanding = True
        try:
            for _ in word:
                keyboard.send("backspace")
                time.sleep(0.005)
            pyperclip.copy(expanded)
            time.sleep(0.05)
            keyboard.send("ctrl+v")
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Snippin", f"No se pudo expandir el texto:\n{exc}")
        finally:
            self.buffer = ""
            self.is_expanding = False
            self.expansion_pending = False
