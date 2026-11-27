from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from tkinter import messagebox
from typing import TypedDict


class SnippetDates(TypedDict, total=False):
    created_at: str | None
    modified_at: str | None


class AppConfig(TypedDict):
    trigger_key: str | int
    trigger_key_name: str
    trigger_modifiers: int
    snippet_dates: dict[str, SnippetDates]
    commands: dict[str, str]


DEFAULT_CONFIG: AppConfig = {
    "trigger_key": 9,
    "trigger_key_name": "TAB",
    "trigger_modifiers": 0,
    "snippet_dates": {},
    "commands": {"ejemplo": "Texto de prueba"},
}


class Config:
    def __init__(self, config_path: Path | None = None) -> None:
        self.config_path = (
            config_path or Path(__file__).resolve().parent / "command.json"
        )

    def load_config(self) -> AppConfig:
        if not self.config_path.exists():
            return deepcopy(DEFAULT_CONFIG)

        try:
            raw_data = json.loads(self.config_path.read_text(encoding="utf-8"))
            if not isinstance(raw_data, dict):
                raise ValueError("La raíz de command.json debe ser un objeto JSON.")  # noqa: TRY004

            commands_value = raw_data.get("commands", {})
            dates_value = raw_data.get("snippet_dates", {})
            if not isinstance(commands_value, dict) or not isinstance(
                dates_value, dict
            ):
                raise ValueError(
                    "Las secciones commands y snippet_dates deben ser objetos."
                )  # noqa: TRY004

            commands: dict[str, str] = {
                str(key): str(value)
                for key, value in commands_value.items()
                if isinstance(key, str) and isinstance(value, str)
            }
            dates: dict[str, SnippetDates] = {}
            for key, value in dates_value.items():
                if isinstance(key, str) and isinstance(value, dict):
                    dates[key] = {
                        "created_at": value.get("created_at"),
                        "modified_at": value.get("modified_at"),
                    }

            config: AppConfig = {
                "trigger_key": raw_data.get("trigger_key", 9),
                "trigger_key_name": str(raw_data.get("trigger_key_name", "TAB")),
                "trigger_modifiers": int(raw_data.get("trigger_modifiers", 0)),
                "snippet_dates": dates,
                "commands": commands,
            }

            for key in commands:
                config["snippet_dates"].setdefault(
                    key, {"created_at": None, "modified_at": None}
                )
            return config
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
            messagebox.showwarning(
                "Snippin",
                "No se pudo leer command.json. Se utilizará la configuración predeterminada.\n\n"
                f"Detalle: {exc}",
            )
            return deepcopy(DEFAULT_CONFIG)

    def save_config(self, config: AppConfig) -> None:
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            serialized = json.dumps(config, ensure_ascii=False, indent=2)
            self.config_path.write_text(serialized, encoding="utf-8")
        except OSError as exc:
            messagebox.showerror(
                "Snippin", f"Error al guardar la configuración:\n{exc}"
            )
