"""Ventana principal de Snippin y coordinación de acciones de interfaz."""
from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from collections.abc import Callable

from config.config import AppConfig
from services.snippet_service import (
    DuplicateSnippetError,
    SnippetService,
    SnippetValidationError,
)
from ui.settings_dialog import SettingsDialog
from ui.theme import (
    BG, BORDER, FG, INPUT, INPUT_HOVER, MUTED, PANEL, PANEL_ALT,
    PURPLE, PURPLE_DARK, PURPLE_LIGHT, RED_DARK, make_button,
)


class MainWindow:
    def __init__(
        self,
        root: tk.Tk,
        config: AppConfig,
        snippet_service: SnippetService,
        on_config_changed: Callable[[], None],
        on_shortcut_changed: Callable[[str], None],
    ) -> None:
        self.root = root
        self.config = config
        self.snippet_service = snippet_service
        self.on_config_changed = on_config_changed
        self.on_shortcut_changed = on_shortcut_changed
        self.editing_key: str | None = None
        self.refreshing = False
        self.build_ui()
        self.refresh_list()

    def build_ui(self) -> None:
        self.root.title("Snippin")
        self.root.geometry("1180x720")
        self.root.minsize(850, 520)
        self.root.configure(bg=BG)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox",
            fieldbackground=INPUT,
            background=INPUT,
            foreground=FG,
            arrowcolor=PURPLE_LIGHT,
            bordercolor=BORDER,
            lightcolor=INPUT,
            darkcolor=INPUT,
            padding=(12, 10),
            relief="flat",
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", INPUT), ("active", INPUT_HOVER)],
            foreground=[("readonly", FG)],
            selectbackground=[("readonly", INPUT)],
            selectforeground=[("readonly", FG)],
            bordercolor=[("focus", PURPLE)],
        )

        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True, padx=18, pady=18)

        topbar = tk.Frame(shell, bg=BG, height=62)
        topbar.pack(fill="x", pady=(0, 16))
        topbar.pack_propagate(False)

        brand = tk.Frame(topbar, bg=BG)
        brand.pack(side="left", fill="y")
        tk.Label(
            brand, text="S", bg=PURPLE_DARK, fg="white",
            font=("Segoe UI", 17, "bold"), width=2, height=1,
        ).pack(side="left", padx=(0, 12), pady=7)
        brand_text = tk.Frame(brand, bg=BG)
        brand_text.pack(side="left", pady=7)
        tk.Label(
            brand_text, text="Snippin", bg=BG, fg=FG,
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="w")
        tk.Label(
            brand_text, text="GESTOR DE FRAGMENTOS DE TEXTO", bg=BG,
            fg=MUTED, font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", pady=(1, 0))
        make_button(
            topbar, "⚙  Configuración", self.show_settings, color=PANEL_ALT
        ).pack(side="right", pady=9)

        content = tk.Frame(shell, bg=BG)
        content.pack(fill="both", expand=True)

        left = tk.Frame(
            content, bg=PANEL, width=310,
            highlightthickness=1, highlightbackground=BORDER,
        )
        left.pack(side="left", fill="y", padx=(0, 14))
        left.pack_propagate(False)

        sidebar_header = tk.Frame(left, bg=PANEL)
        sidebar_header.pack(fill="x", padx=17, pady=(17, 12))
        tk.Label(
            sidebar_header, text="Tus snippets", bg=PANEL, fg=FG,
            font=("Segoe UI", 13, "bold"),
        ).pack(side="left")
        make_button(
            sidebar_header, "+ Nuevo", self.new_snippet, color=PURPLE_DARK
        ).pack(side="right")

        search_wrap = tk.Frame(
            left, bg=INPUT, highlightthickness=1, highlightbackground=BORDER
        )
        search_wrap.pack(fill="x", padx=14, pady=(0, 10))
        tk.Label(
            search_wrap, text="⌕", bg=INPUT, fg=PURPLE_LIGHT,
            font=("Segoe UI", 17, "bold"),
        ).pack(side="left", padx=(10, 4))
        self.search_var = tk.StringVar()
        search = tk.Entry(
            search_wrap, textvariable=self.search_var, bg=INPUT, fg=FG,
            insertbackground=PURPLE_LIGHT, relief="flat",
            font=("Segoe UI", 10), borderwidth=0,
        )
        search.pack(side="left", fill="x", expand=True, ipady=10, padx=(0, 10))
        search.bind("<KeyRelease>", self._on_search)

        sort_wrap = tk.Frame(left, bg=PANEL)
        sort_wrap.pack(fill="x", padx=14, pady=(0, 12))
        tk.Label(
            sort_wrap, text="ORDENAR POR", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", pady=(0, 5))
        self.sort_var = tk.StringVar(value="Nombre (A-Z)")
        sort = ttk.Combobox(
            sort_wrap, textvariable=self.sort_var, state="readonly",
            values=[
                "Nombre (A-Z)", "Nombre (Z-A)", "Recién creado",
                "Más antiguo", "Recién modificado",
            ],
            style="Dark.TCombobox",
        )
        sort.pack(fill="x")
        sort.bind("<<ComboboxSelected>>", self._on_sort)

        list_area = tk.Frame(left, bg=PANEL)
        list_area.pack(fill="both", expand=True, padx=9, pady=(0, 10))
        self.listbox = tk.Listbox(
            list_area, bg=PANEL, fg=FG, selectbackground=PURPLE_DARK,
            selectforeground="white", relief="flat", bd=0,
            font=("Segoe UI", 10), activestyle="none",
            highlightthickness=0, selectborderwidth=0, exportselection=False,
        )
        self.listbox.pack(fill="both", expand=True, padx=3)
        self.listbox.bind("<<ListboxSelect>>", self.select_snippet)

        right = tk.Frame(
            content, bg=PANEL, highlightthickness=1, highlightbackground=BORDER
        )
        right.pack(side="left", fill="both", expand=True)

        editor_head = tk.Frame(right, bg=PANEL)
        editor_head.pack(fill="x", padx=25, pady=(22, 18))
        self.title_label = tk.Label(
            editor_head, text="Nuevo snippet", bg=PANEL, fg=FG,
            font=("Segoe UI", 18, "bold"), anchor="w",
        )
        self.title_label.pack(anchor="w")
        tk.Label(
            editor_head, text="Crea y administra tus expansiones de texto.",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(4, 0))

        # La barra de acciones se reserva abajo para conservar los botones visibles.
        actions = tk.Frame(right, bg=PANEL)
        actions.pack(side="bottom", fill="x", padx=25, pady=(3, 18))
        make_button(
            actions, "Guardar cambios", self.save_snippet, color=PURPLE_DARK
        ).pack(side="left", padx=(0, 9))
        self.delete_button = make_button(
            actions, "Eliminar", self.delete_snippet, color=RED_DARK
        )
        self.delete_button.pack(side="left")
        self.delete_button.pack_forget()

        editor_body = tk.Frame(right, bg=PANEL)
        editor_body.pack(fill="both", expand=True, padx=25, pady=(0, 8))
        tk.Label(
            editor_body, text="COMANDO", bg=PANEL, fg=PURPLE_LIGHT,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", pady=(0, 7))
        key_wrap = tk.Frame(
            editor_body, bg=INPUT, highlightthickness=1, highlightbackground=BORDER
        )
        key_wrap.pack(fill="x", pady=(0, 20))
        self.key_entry = tk.Entry(
            key_wrap, bg=INPUT, fg=FG, insertbackground=PURPLE_LIGHT,
            relief="flat", font=("Consolas", 11), borderwidth=0,
        )
        self.key_entry.pack(fill="x", ipady=11, padx=12)

        tk.Label(
            editor_body, text="TEXTO EXPANDIDO", bg=PANEL, fg=PURPLE_LIGHT,
            font=("Segoe UI", 8, "bold"),
        ).pack(anchor="w", pady=(0, 7))
        text_wrap = tk.Frame(
            editor_body, bg=INPUT, highlightthickness=1, highlightbackground=BORDER
        )
        text_wrap.pack(fill="both", expand=True)
        self.value_text = tk.Text(
            text_wrap, bg=INPUT, fg=FG, insertbackground=PURPLE_LIGHT,
            relief="flat", wrap="word", font=("Consolas", 11),
            undo=True, padx=14, pady=13, spacing1=3,
            selectbackground=PURPLE_DARK,
        )
        self.value_text.pack(fill="both", expand=True)

        tk.Label(
            shell,
            text="  ●  Snippin está activo     ·     Al escribir un espacio, Enter o Tab se reinicia la captura del texto anterior.",
            bg=BG, fg=MUTED, font=("Segoe UI", 8), anchor="w",
        ).pack(side="bottom", fill="x", pady=(12, 0))

    def _on_search(self, _event: tk.Event) -> None:
        self.refresh_list()

    def _on_sort(self, _event: tk.Event) -> None:
        self.refresh_list()

    def refresh_list(self) -> None:
        if not hasattr(self, "listbox"):
            return
        selected = self.editing_key
        keys = self.snippet_service.list_snippets(
            self.search_var.get(), self.sort_var.get()
        )
        self.refreshing = True
        try:
            self.listbox.delete(0, "end")
            self.listbox.selection_clear(0, "end")
            for key in keys:
                self.listbox.insert("end", key)
            if selected is not None and selected in keys:
                index = keys.index(selected)
                self.listbox.selection_set(index)
                self.listbox.activate(index)
                self.listbox.see(index)
        finally:
            self.refreshing = False

    def select_snippet(self, _event: tk.Event | None = None) -> None:
        if self.refreshing:
            return
        selection = self.listbox.curselection()
        if not selection:
            return
        index = selection[0]
        key = str(self.listbox.get(index))
        value = self.snippet_service.get_snippet(key)
        if value is None:
            return

        self.editing_key = key
        self.key_entry.configure(state="normal")
        self.key_entry.delete(0, "end")
        self.key_entry.insert(0, key)
        self.key_entry.configure(state="disabled")
        self.value_text.delete("1.0", "end")
        self.value_text.insert("1.0", value)
        self.title_label.configure(text="Editando Snippet")
        if not self.delete_button.winfo_manager():
            self.delete_button.pack(side="left")

    def new_snippet(self) -> None:
        self.editing_key = None
        self.listbox.selection_clear(0, "end")
        self.key_entry.configure(state="normal")
        self.key_entry.delete(0, "end")
        self.value_text.delete("1.0", "end")
        self.title_label.configure(text="Nuevo Snippet")
        self.delete_button.pack_forget()
        self.key_entry.focus_set()

    def save_snippet(self) -> None:
        key = self.key_entry.get()
        value = self.value_text.get("1.0", "end-1c")
        try:
            saved_key = self.snippet_service.save_snippet(
                key, value, original_key=self.editing_key
            )
        except DuplicateSnippetError as exc:
            messagebox.showwarning("Snippin", str(exc), parent=self.root)
            return
        except SnippetValidationError as exc:
            messagebox.showwarning("Snippin", str(exc), parent=self.root)
            return

        self.editing_key = saved_key
        self.on_config_changed()
        self.refresh_list()
        self.new_snippet()

    def delete_snippet(self) -> None:
        key = self.editing_key
        if not key:
            return
        confirmed = messagebox.askyesno(
            "Snippin", f"¿Eliminar el snippet '{key}'?", parent=self.root
        )
        if not confirmed:
            return
        if self.snippet_service.delete_snippet(key):
            self.on_config_changed()
        self.new_snippet()
        self.refresh_list()

    def show_settings(self) -> None:
        SettingsDialog(
            self.root,
            self.config["trigger_key_name"],
            self.on_shortcut_changed,
        )
