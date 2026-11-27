from __future__ import annotations

import re
from typing import Literal

from config.config import AppConfig
from utils.dates import parse_date, utc_now

SortMode = Literal[
    "Nombre (A-Z)",
    "Nombre (Z-A)",
    "Recién creado",
    "Más antiguo",
    "Recién modificado",
]


class SnippetValidationError(ValueError):
    """Error de validación que puede mostrarse directamente en la interfaz."""


class DuplicateSnippetError(SnippetValidationError):
    """Se intenta renombrar un snippet usando una clave ya existente."""


class SnippetService:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    @property
    def commands(self) -> dict[str, str]:
        return self.config["commands"]

    def save_snippet(
        self, key: str, value: str, original_key: str | None = None
    ) -> str:
        normalized_key = key.strip().lower()
        if not normalized_key or not value.strip():
            raise SnippetValidationError("Completa el comando y el texto expandido.")
        if not re.fullmatch(r"[a-z0-9]+", normalized_key, flags=re.ASCII):
            raise SnippetValidationError(
                "El comando solo puede contener letras ASCII y números, sin espacios."
            )
        if (
            original_key
            and normalized_key != original_key
            and normalized_key in self.commands
        ):
            raise DuplicateSnippetError(
                f"Ya existe un snippet con el comando '{normalized_key}'."
            )

        now = utc_now()
        dates = self.config["snippet_dates"]

        if original_key and original_key != normalized_key:
            self.commands.pop(original_key, None)
            dates.pop(original_key, None)

        snippet_dates = dates.setdefault(
            normalized_key,
            {"created_at": now, "modified_at": now},
        )
        snippet_dates.setdefault("created_at", now)
        snippet_dates["modified_at"] = now
        self.commands[normalized_key] = value
        return normalized_key

    def delete_snippet(self, key: str) -> bool:
        if key not in self.commands:
            return False
        self.commands.pop(key, None)
        self.config["snippet_dates"].pop(key, None)
        return True

    def get_snippet(self, key: str) -> str | None:
        return self.commands.get(key)

    def list_snippets(
        self, query: str = "", sort_mode: SortMode = "Nombre (A-Z)"
    ) -> list[str]:
        normalized_query = query.strip().casefold()
        keys = [
            key
            for key, value in self.commands.items()
            if normalized_query in key.casefold()
            or normalized_query in value.casefold()
        ]
        dates = self.config["snippet_dates"]

        if sort_mode == "Nombre (Z-A)":
            keys.sort(key=str.casefold, reverse=True)
        elif sort_mode == "Recién creado":
            keys.sort(
                key=lambda item: parse_date(dates.get(item, {}).get("created_at")),
                reverse=True,
            )
        elif sort_mode == "Más antiguo":
            keys.sort(
                key=lambda item: parse_date(dates.get(item, {}).get("created_at"))
            )
        elif sort_mode == "Recién modificado":
            keys.sort(
                key=lambda item: parse_date(dates.get(item, {}).get("modified_at")),
                reverse=True,
            )
        else:
            keys.sort(key=str.casefold)
        return keys
