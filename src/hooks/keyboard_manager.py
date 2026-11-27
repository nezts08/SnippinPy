from __future__ import annotations

from collections.abc import Callable

import keyboard

from hooks.events import KeyboardEventLike


class KeyboardManager:
    def __init__(
        self,
        on_key_event: Callable[[KeyboardEventLike], None],
        on_trigger: Callable[[], None],
    ) -> None:
        self.on_key_event = on_key_event
        self.on_trigger = on_trigger
        self.hook_handle: object | None = None
        self.hotkey_handle: object | None = None

    def install(self, shortcut: str) -> None:
        self.close()
        normalized_shortcut = shortcut.lower().replace(" ", "")
        normalized_shortcut = normalized_shortcut.replace("win+", "windows+")

        self.hook_handle = keyboard.hook(self.on_key_event, suppress=False)
        try:
            self.hotkey_handle = keyboard.add_hotkey(
                normalized_shortcut,
                self.on_trigger,
                suppress=True,
                trigger_on_release=False,
            )
        except Exception:
            if self.hook_handle is not None:
                keyboard.unhook(self.hook_handle)
                self.hook_handle = None
            raise

    def close(self) -> None:
        if self.hotkey_handle is not None:
            try:
                keyboard.remove_hotkey(self.hotkey_handle)
            finally:
                self.hotkey_handle = None
        if self.hook_handle is not None:
            try:
                keyboard.unhook(self.hook_handle)
            finally:
                self.hook_handle = None
