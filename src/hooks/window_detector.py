from __future__ import annotations

import os


def is_own_window_active() -> bool:
    try:
        import win32gui
        import win32process

        hwnd = win32gui.GetForegroundWindow()
        if not hwnd:
            return False
        _, process_id = win32process.GetWindowThreadProcessId(hwnd)
        return process_id == os.getpid()
    except (ImportError, OSError, RuntimeError):
        return False
