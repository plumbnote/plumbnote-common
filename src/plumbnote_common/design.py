"""Plumbnote design tokens: colour, type, spacing, radius and motion for every Plumb app.

Pure Python (no Qt) so CLIs, tests and non-Qt front ends can read the same values.
The Qt layer that turns these into a stylesheet lives in ``plumbnote_common.qt``.

One neutral palette per theme is shared by the whole family; only the accent changes per
app (``APP_ACCENTS``). Each accent has a dark-theme and a light-theme value, chosen so text
on the accent and accent-coloured text both reach WCAG AA (4.5:1); tests enforce this.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

THEMES = ("dark", "light", "system")

# (dark-theme accent, light-theme accent). Apps that already had an accent keep it.
APP_ACCENTS: Dict[str, Tuple[str, str]] = {
    "plumbnote": ("#79ccf3", "#0a6c9e"),     # brand sky
    "plumbcenter": ("#79ccf3", "#0a6c9e"),
    "plumbdoctor": ("#34d399", "#047857"),   # emerald, matching its catalogue tile
    "plumbcheck": ("#38bdf8", "#0369a1"),
    "plumbcode": ("#a5b4fc", "#4f46e5"),
    "plumbgate": ("#fcd34d", "#975a06"),
    "plumbscout": ("#dbcf77", "#6f6214"),    # its 1.x gold (#DBCF77 / #8A7B20, deepened for AA)
    "plumbstudio": ("#c4b5fd", "#6d28d9"),
    "plumbbridge": ("#5eead4", "#0f766e"),
}

FONT_UI = "Inter"
FONT_MONO = "JetBrains Mono"

# Pixel sizes; desktop UI, so 13px body.
TYPE = {"caption": 11, "small": 12, "body": 13, "subhead": 15, "title": 18, "display": 22}
WEIGHT = {"regular": 400, "medium": 500, "semibold": 600}
SPACE = {"xxs": 2, "xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24, "xxl": 32, "xxxl": 48}
RADIUS = {"sm": 4, "md": 6, "lg": 8, "xl": 12}
# Milliseconds. Motion is for state changes only (hover, toasts, spinners), never decoration.
MOTION = {"fast": 120, "base": 180, "slow": 240, "spinner_frame": 16}
CONTROL_HEIGHT = {"sm": 24, "md": 30, "lg": 36}
SIDEBAR_WIDTH = 208


@dataclass(frozen=True)
class Palette:
    """Every colour a Plumb window uses. Field names are the shared QSS vocabulary."""

    name: str
    bg_window: str
    bg_sidebar: str
    bg_surface: str
    bg_surface_alt: str
    bg_surface_hover: str
    bg_input: str
    bg_input_focus: str
    bg_code: str
    border_subtle: str
    border_default: str
    border_strong: str
    text_primary: str
    text_secondary: str
    text_muted: str
    text_on_accent: str
    accent: str
    accent_hover: str
    accent_pressed: str
    accent_soft: str
    accent_border: str
    success: str
    success_soft: str
    warning: str
    warning_soft: str
    danger: str
    danger_soft: str
    info: str
    info_soft: str
    neutral: str
    neutral_soft: str
    scroll_handle: str
    scroll_handle_hover: str


_NEUTRALS = {
    "dark": dict(
        bg_window="#0e0f12", bg_sidebar="#121317", bg_surface="#17181d", bg_surface_alt="#1c1e24",
        bg_surface_hover="#22242b", bg_input="#111216", bg_input_focus="#14151a", bg_code="#0b0c0f",
        border_subtle="#24262d", border_default="#2f323a", border_strong="#40444e",
        text_primary="#ecedf0", text_secondary="#b6b9c1", text_muted="#8d919b",
        success="#4cc38a", success_soft="#14271e", warning="#e3b341", warning_soft="#2b2413",
        danger="#f2766b", danger_soft="#2e1a19", neutral="#9a9ea8", neutral_soft="#23252c",
        scroll_handle="#30333b", scroll_handle_hover="#454954",
    ),
    "light": dict(
        bg_window="#f6f7f9", bg_sidebar="#eff1f4", bg_surface="#ffffff", bg_surface_alt="#fafbfc",
        bg_surface_hover="#f0f2f5", bg_input="#ffffff", bg_input_focus="#ffffff", bg_code="#f3f4f6",
        border_subtle="#e4e6ea", border_default="#d3d6dc", border_strong="#b3b8c1",
        text_primary="#15171c", text_secondary="#41454e", text_muted="#646974",
        success="#177340", success_soft="#e5f4ea", warning="#8a5a00", warning_soft="#fdf3d8",
        danger="#c4302b", danger_soft="#fdeceb", neutral="#525862", neutral_soft="#eceef1",
        scroll_handle="#cfd3d9", scroll_handle_hover="#aeb4bd",
    ),
}


def _rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"expected #rrggbb, got {hex_color!r}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    """Blend colour ``a`` towards ``b`` by ``t`` (0 = a, 1 = b)."""
    ra, rb = _rgb(a), _rgb(b)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ra, rb))


def luminance(hex_color: str) -> float:
    """WCAG relative luminance."""
    def ch(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in _rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio between two colours (1.0 to 21.0)."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def accent_for(app_id: Optional[str], theme: str) -> str:
    """The accent for ``app_id`` in a resolved theme ("dark" or "light"); brand sky if unknown."""
    dark, light = APP_ACCENTS.get((app_id or "").lower(), APP_ACCENTS["plumbnote"])
    return light if theme == "light" else dark


def palette(theme: str, app_id: Optional[str] = None, accent: Optional[str] = None) -> Palette:
    """The full palette for a resolved theme ("dark" or "light").

    ``accent`` overrides the app's accent; it should be the value for this theme.
    "system" is not resolved here (that needs the OS): use ``plumbnote_common.qt.resolve_theme``.
    """
    name = "light" if str(theme).lower() == "light" else "dark"
    n = _NEUTRALS[name]
    a = accent or accent_for(app_id, name)
    surface = n["bg_surface"]
    on_accent = "#0b0c0f" if contrast(a, "#0b0c0f") >= contrast(a, "#ffffff") else "#ffffff"
    toward = "#ffffff" if name == "dark" else "#000000"
    return Palette(
        name=name,
        text_on_accent=on_accent,
        accent=a,
        accent_hover=mix(a, toward, 0.12),
        accent_pressed=mix(a, "#000000", 0.14),
        accent_soft=mix(surface, a, 0.14 if name == "dark" else 0.11),
        accent_border=mix(surface, a, 0.45),
        info=a,
        info_soft=mix(surface, a, 0.14 if name == "dark" else 0.11),
        **n,
    )

