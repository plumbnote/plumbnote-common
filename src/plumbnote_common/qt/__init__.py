"""Qt (PySide6) layer of the Plumbnote design system: theme, fonts, icons and a few components.

Needs PySide6 (``pip install plumbnote-common[qt]``). Typical use, before any widget exists::

    from plumbnote_common import qt as pn
    app = QApplication(sys.argv)
    pn.load_fonts()
    resolved = pn.apply_theme(app, "system", app_id="plumbcenter")   # -> "dark" or "light"
    pn.watch_system_theme(app, lambda: pn.apply_theme(app, "system", app_id="plumbcenter"))
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional, Tuple, Union

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QFontDatabase, QGuiApplication, QIcon, QPainter, QPalette, QPixmap

from ..design import Palette, palette
from .style import build_stylesheet

__all__ = [
    "ASSETS", "resolve_theme", "theme_palette", "apply_theme", "watch_system_theme",
    "load_fonts", "icon", "icon_pixmap", "icon_names", "build_stylesheet",
]

ASSETS = Path(__file__).resolve().parent.parent / "assets"


def resolve_theme(theme: Optional[str]) -> str:
    """"dark" or "light". "system" (or anything unknown) follows the OS; dark if the OS does not say."""
    name = str(theme or "system").strip().lower()
    if name in ("dark", "light"):
        return name
    app = QGuiApplication.instance()
    if app is not None:
        scheme = app.styleHints().colorScheme()
        if scheme == Qt.ColorScheme.Light:
            return "light"
    return "dark"


def theme_palette(theme: Optional[str], app_id: Optional[str] = None) -> Palette:
    """The palette for a theme name, "system" resolved."""
    return palette(resolve_theme(theme), app_id)


def _qpalette(t: Palette) -> QPalette:
    """A QPalette for the bits a stylesheet does not reach (native dialogs, menus, caret)."""
    p = QPalette()
    roles = {
        QPalette.ColorRole.Window: t.bg_window, QPalette.ColorRole.WindowText: t.text_primary,
        QPalette.ColorRole.Base: t.bg_input, QPalette.ColorRole.AlternateBase: t.bg_surface_alt,
        QPalette.ColorRole.Text: t.text_primary, QPalette.ColorRole.Button: t.bg_surface_alt,
        QPalette.ColorRole.ButtonText: t.text_primary, QPalette.ColorRole.ToolTipBase: t.bg_surface,
        QPalette.ColorRole.ToolTipText: t.text_primary, QPalette.ColorRole.Highlight: t.accent,
        QPalette.ColorRole.HighlightedText: t.text_on_accent, QPalette.ColorRole.Link: t.accent,
        QPalette.ColorRole.PlaceholderText: t.text_muted, QPalette.ColorRole.BrightText: t.text_primary,
    }
    for role, value in roles.items():
        p.setColor(role, QColor(value))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(t.text_muted))
    return p


def apply_theme(app, theme: Optional[str], app_id: Optional[str] = None,
                accent: Union[str, Tuple[str, str], None] = None) -> str:
    """Style the whole application; returns the resolved theme ("dark" or "light").

    ``accent`` overrides the app's accent: one colour, or a (dark-theme, light-theme) pair.
    Call it before building widgets when you can: restyling an existing widget tree costs
    roughly 100 ms on a full window.
    """
    name = resolve_theme(theme)
    if isinstance(accent, (tuple, list)):
        accent = accent[1] if name == "light" else accent[0]
    t = palette(name, app_id, accent)
    if app.styleSheet():
        # Swapping one stylesheet straight for another can crash Qt (access violation in the
        # repolish) once many widgets exist; clearing first costs one extra repolish.
        app.setStyleSheet("")
    app.setPalette(_qpalette(t))
    app.setStyleSheet(build_stylesheet(t))
    return t.name


def watch_system_theme(app, callback: Callable[[], None]) -> None:
    """Call ``callback`` when the OS switches between dark and light (Qt 6.5+; no-op before)."""
    hints = app.styleHints()
    signal = getattr(hints, "colorSchemeChanged", None)
    if signal is not None:
        signal.connect(lambda *_: callback())


_loaded_fonts: Optional[tuple] = None


def load_fonts() -> tuple:
    """Register the bundled Inter and JetBrains Mono faces once; returns the family names.

    Both fonts are SIL OFL 1.1 (licence texts next to the files). A face that fails to load is
    skipped: the stylesheet lists system fallbacks.
    """
    global _loaded_fonts
    if _loaded_fonts is None:
        families = set()
        for path in sorted((ASSETS / "fonts").glob("*.ttf")):
            fid = QFontDatabase.addApplicationFont(str(path))
            if fid >= 0:
                families.update(QFontDatabase.applicationFontFamilies(fid))
        _loaded_fonts = tuple(sorted(families))
    return _loaded_fonts


def icon_names() -> list:
    """Names of the bundled Lucide icons (ISC licence, see assets/icons/LICENSE-lucide.txt)."""
    return sorted(p.stem for p in (ASSETS / "icons").glob("*.svg"))


@lru_cache(maxsize=None)
def _svg(name: str) -> str:
    path = ASSETS / "icons" / f"{name}.svg"
    if not path.is_file():
        raise KeyError(f"no bundled icon {name!r}; add the Lucide SVG to plumbnote_common/assets/icons")
    return path.read_text(encoding="utf-8")


@lru_cache(maxsize=512)
def icon_pixmap(name: str, color: str, size: int = 16, stroke: float = 1.75, dpr: float = 2.0) -> QPixmap:
    """A Lucide icon drawn in ``color`` at ``size`` logical pixels."""
    from PySide6.QtSvg import QSvgRenderer   # QtSvg loads only when the first icon is drawn

    data = _svg(name).replace("currentColor", color).replace('stroke-width="2"', f'stroke-width="{stroke}"')
    renderer = QSvgRenderer(QByteArray(data.encode("utf-8")))
    px = max(1, round(size * dpr))
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, px, px))
    painter.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def icon(name: str, color: str, size: int = 16, stroke: float = 1.75, disabled: Optional[str] = None) -> QIcon:
    """A QIcon for a bundled Lucide icon; ``disabled`` sets the colour used when the widget is disabled."""
    ic = QIcon(icon_pixmap(name, color, size, stroke))
    if disabled:
        ic.addPixmap(icon_pixmap(name, disabled, size, stroke), QIcon.Mode.Disabled)
    return ic
