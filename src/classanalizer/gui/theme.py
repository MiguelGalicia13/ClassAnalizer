"""Palette, typography and ttk styles for the desktop workspace."""

import tkinter as tk
from tkinter import font, ttk

BACKGROUND = "#0F172A"
SIDEBAR = "#172033"
CARD = "#1E293B"
ACCENT = "#3B82F6"
HOVER = "#2563EB"
SELECTED = "#263D60"
SELECTED_TEXT = "#93C5FD"
BORDER = "#334155"
TEXT = "#F1F5F9"
MUTED = "#94A3B8"
DISABLED = "#64748B"
RED = "#EF4444"
DANGER_HOVER = "#B91C1C"
GREEN = "#22C55E"
AMBER = "#F59E0B"

SMALL, GAP, FIELD, PANEL, MARGIN = 4, 8, 12, 16, 24
SIDEBAR_WIDTH = 192
SCROLLBAR_WIDTH = 12

STATUS_COLORS = {
    "neutral": MUTED,
    "processing": SELECTED_TEXT,
    "recording": RED,
    "success": GREEN,
    "error": RED,
    "warning": AMBER,
}


def apply(root: tk.Tk) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")
    families = {family.casefold(): family for family in font.families(root)}
    sans = next(
        (families[name] for name in ("segoe ui", "inter", "noto sans", "arial") if name in families),
        font.nametofont("TkDefaultFont", root).actual("family"),
    )
    mono = next(
        (families[name] for name in ("consolas", "dejavu sans mono") if name in families),
        font.nametofont("TkFixedFont", root).actual("family"),
    )
    root.configure(background=BACKGROUND)
    style.configure(".", font=(sans, 10), background=BACKGROUND, foreground=TEXT)
    style.configure("App.TFrame", background=BACKGROUND)
    style.configure("Sidebar.TFrame", background=SIDEBAR)
    style.configure("Header.TFrame", background=SIDEBAR)
    style.configure("Status.TFrame", background=SIDEBAR)
    style.configure("Card.TFrame", background=CARD, borderwidth=1, relief="solid", bordercolor=BORDER)
    style.configure("NavLine.TFrame", background=SIDEBAR)
    style.configure("Selected.NavLine.TFrame", background=ACCENT)
    style.configure("Divider.TFrame", background=BORDER)

    for name, surface, color, size, weight in (
        ("Title", BACKGROUND, TEXT, 23, "bold"),
        ("Subtitle", BACKGROUND, MUTED, 10, "normal"),
        ("Brand", SIDEBAR, TEXT, 13, "bold"),
        ("SidebarCaption", SIDEBAR, MUTED, 9, "bold"),
        ("Header", SIDEBAR, MUTED, 10, "normal"),
        ("Status", SIDEBAR, TEXT, 9, "normal"),
        ("Section", CARD, TEXT, 14, "bold"),
        ("CardText", CARD, TEXT, 10, "normal"),
        ("CardCaption", CARD, MUTED, 9, "bold"),
    ):
        style.configure(
            f"{name}.TLabel", background=surface, foreground=color, font=(sans, size, weight),
        )
    style.configure("Timer.TLabel", background=CARD, foreground=TEXT, font=(mono, 34, "bold"))
    for tone, color in STATUS_COLORS.items():
        style.configure(f"{tone}.Header.TLabel", foreground=color)
        style.configure(f"{tone}.CardText.TLabel", foreground=color)

    for name, fill, ink, hover, hover_ink in (
        ("Primary", ACCENT, BACKGROUND, HOVER, TEXT),
        ("Secondary", CARD, TEXT, SELECTED, SELECTED_TEXT),
        ("Danger", RED, BACKGROUND, DANGER_HOVER, TEXT),
        ("Navigation", SIDEBAR, MUTED, CARD, TEXT),
    ):
        button = f"{name}.TButton"
        navigation = name == "Navigation"
        inactive = SIDEBAR if navigation else CARD
        style.configure(
            button, background=fill, foreground=ink, bordercolor=BORDER if name == "Secondary" else fill,
            lightcolor=fill, darkcolor=fill, padding=(FIELD, GAP), anchor="w" if navigation else "center",
            focusthickness=1, focuscolor=ink,
        )
        pressed, pressed_ink = (hover, hover_ink) if name == "Danger" else (SELECTED, SELECTED_TEXT)
        style.map(
            button,
            background=[("disabled", inactive), ("selected", SELECTED),
                        ("pressed", pressed), ("active", hover)],
            foreground=[("disabled", DISABLED), ("selected", SELECTED_TEXT),
                        ("pressed", pressed_ink), ("active", hover_ink)],
            bordercolor=[("disabled", SIDEBAR if navigation else BORDER), ("focus", SELECTED_TEXT)],
            lightcolor=[("disabled", inactive), ("pressed", pressed)],
            darkcolor=[("disabled", inactive), ("pressed", pressed)],
            focuscolor=[("pressed", pressed_ink), ("active", hover_ink)],
        )

    for field in ("App.TEntry", "App.TCombobox"):
        style.configure(
            field, fieldbackground=BACKGROUND, background=CARD, foreground=TEXT, arrowcolor=TEXT,
            insertcolor=TEXT, selectbackground=SELECTED, selectforeground=TEXT, padding=(GAP, GAP),
            bordercolor=BORDER, lightcolor=BACKGROUND, darkcolor=BACKGROUND,
        )
        style.map(
            field, fieldbackground=[("disabled", CARD), ("readonly", BACKGROUND)],
            foreground=[("disabled", DISABLED), ("readonly", TEXT)],
            background=[("active", SELECTED)],
            arrowcolor=[("disabled", DISABLED), ("active", SELECTED_TEXT)],
            bordercolor=[("focus", ACCENT)],
        )
    for option, color in (
        ("background", CARD), ("foreground", TEXT),
        ("selectBackground", SELECTED), ("selectForeground", SELECTED_TEXT),
    ):
        root.option_add(f"*TCombobox*Listbox.{option}", color)
    root.option_add("*TCombobox*Listbox.font", (sans, 10))

    # Clam's radiobutton has no frame of its own.
    style.layout("Source.TRadiobutton", [
        ("Radiobutton.border", {"sticky": "nswe", "children": style.layout("TRadiobutton")}),
    ])
    style.configure(
        "Source.TRadiobutton", background=SIDEBAR, foreground=TEXT, bordercolor=BORDER,
        borderwidth=1, relief="solid", lightcolor=SIDEBAR, darkcolor=SIDEBAR, indicatorbackground=BACKGROUND,
        indicatorforeground=TEXT, indicatormargin=(0, 0, GAP, 0), padding=(GAP, GAP),
        focuscolor=SELECTED_TEXT,
    )
    style.map(
        "Source.TRadiobutton", background=[("selected", SELECTED), ("active", CARD)],
        foreground=[("disabled", DISABLED), ("selected", SELECTED_TEXT)],
        bordercolor=[("focus", SELECTED_TEXT), ("selected", ACCENT)],
        indicatorbackground=[("disabled", BORDER), ("selected", ACCENT)],
    )

    style.configure(
        "Workspace.TNotebook", padding=0, borderwidth=0, tabmargins=0,
        background=BACKGROUND, bordercolor=BACKGROUND, lightcolor=BACKGROUND, darkcolor=BACKGROUND,
    )
    style.layout("Workspace.TNotebook.Tab", [])
    style.configure(
        "Previews.TNotebook", background=SIDEBAR, bordercolor=BORDER, tabmargins=0,
        lightcolor=BORDER, darkcolor=BORDER,
    )
    style.configure(
        "Previews.TNotebook.Tab", background=SIDEBAR, foreground=MUTED, padding=(FIELD, GAP),
        lightcolor=SIDEBAR, darkcolor=SIDEBAR, bordercolor=BORDER, focuscolor=SELECTED_TEXT,
    )
    style.map(
        "Previews.TNotebook.Tab",
        background=[("selected", SELECTED), ("active", CARD)],
        foreground=[("selected", SELECTED_TEXT), ("active", TEXT)],
        lightcolor=[("selected", BORDER), ("!selected", BORDER)],
        padding=[("selected", (FIELD, GAP))],
    )
    style.configure(
        "App.Vertical.TScrollbar", width=SCROLLBAR_WIDTH, arrowsize=SCROLLBAR_WIDTH,
        troughcolor=BACKGROUND, background=BORDER, bordercolor=BACKGROUND,
        lightcolor=BORDER, darkcolor=BORDER, arrowcolor=MUTED,
    )
    style.map("App.Vertical.TScrollbar", background=[("active", SELECTED)])
    style.configure(
        "App.Horizontal.TProgressbar", thickness=6, troughcolor=BORDER, background=ACCENT,
        bordercolor=SIDEBAR, lightcolor=ACCENT, darkcolor=ACCENT,
    )
    style.configure(
        "Idle.App.Horizontal.TProgressbar", background=BORDER, lightcolor=BORDER, darkcolor=BORDER,
        bordercolor=BORDER, pbarrelief="flat",
    )
    root.option_add("*Text.font", (mono, 10))
