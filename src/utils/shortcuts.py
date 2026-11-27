from __future__ import annotations

MODIFIER_BITS = {"ctrl": 1, "alt": 2, "shift": 4, "windows": 8}


def normalize_shortcut(shortcut: str) -> str:
    normalized = shortcut.strip().lower().replace(" ", "")
    return normalized.replace("win+", "windows+")


def shortcut_modifier_bits(shortcut: str) -> int:
    parts = normalize_shortcut(shortcut).split("+")
    return sum(MODIFIER_BITS.get(part, 0) for part in parts[:-1])


def display_shortcut(shortcut: str) -> str:
    parts = normalize_shortcut(shortcut).split("+")
    labels = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "windows": "Win"}
    formatted = [
        labels.get(
            part,
            part.upper() if part.startswith("f") or part == "tab" else part.title(),
        )
        for part in parts
    ]
    return " + ".join(formatted)
