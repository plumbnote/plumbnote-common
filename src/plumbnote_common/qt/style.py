"""The shared Plumbnote Qt stylesheet, generated from a :class:`~plumbnote_common.design.Palette`.

Widgets opt in with dynamic properties and object names; this is the vocabulary every Plumb
app uses (see DESIGN.md):

* shell: ``#sidebar``, ``#brandTitle``, ``#brandSubtitle``, ``#sidebarDivider``, ``#statusBar``,
  ``QPushButton[navItem="true"][active="true"]``, ``#logOutput``
* text: ``QLabel[role=pageTitle|pageSubtitle|sectionTitle|cardTitle|cardBody|muted|mono|emptyTitle|emptyBody|sectionLabel]``
* surfaces: ``QFrame[card|panel|subpanel="true"]``, ``QFrame[banner="true"][tone=...]``
* controls: ``QPushButton[variant=primary|danger|ghost|link]``, ``QPushButton[size="sm"]``,
  ``QFrame[segmented="true"]`` holding ``QPushButton[segment="true"][selected="true"]``
* status: ``QLabel[badge="true"][badgeTone=success|warning|danger|info|neutral]``
"""

from __future__ import annotations

from ..design import FONT_MONO, FONT_UI, RADIUS, TYPE, Palette


def build_stylesheet(t: Palette) -> str:
    """Return the application QSS for palette ``t``."""
    # One family only: a QSS fallback list makes Qt scan every system font (~0.8 s at startup
    # on Windows). Both fonts are bundled, and Qt still falls back per glyph on its own.
    ui = f'"{FONT_UI}"'
    mono = f'"{FONT_MONO}"'
    r_sm, r_md, r_lg, r_xl = RADIUS["sm"], RADIUS["md"], RADIUS["lg"], RADIUS["xl"]
    return f"""
QWidget {{
    color: {t.text_primary};
    font-family: {ui};
    font-size: {TYPE["body"]}px;
    selection-background-color: {t.accent_soft};
    selection-color: {t.text_primary};
}}
QMainWindow, QDialog, QWidget#centralRoot {{ background-color: {t.bg_window}; }}

/* ---- shell ---- */
QFrame#sidebar {{ background-color: {t.bg_sidebar}; border-right: 1px solid {t.border_subtle}; }}
QLabel#brandTitle {{ font-size: {TYPE["body"]}px; font-weight: 600; color: {t.text_primary}; }}
QLabel#brandSubtitle {{ font-size: {TYPE["caption"]}px; color: {t.text_muted}; }}
QFrame#sidebarDivider {{ background-color: {t.border_subtle}; max-height: 1px; min-height: 1px; border: none; }}
QLabel[role="sectionLabel"] {{
    font-size: {TYPE["caption"]}px; font-weight: 600; color: {t.text_muted}; padding: 0 10px;
}}
QPushButton[navItem="true"] {{
    background-color: transparent; color: {t.text_secondary};
    border: none; border-radius: {r_md}px;
    padding: 6px 10px; text-align: left; font-weight: 500; min-height: 18px;
}}
QPushButton[navItem="true"]:hover {{ background-color: {t.bg_surface_hover}; color: {t.text_primary}; }}
QPushButton[navItem="true"][active="true"] {{ background-color: {t.accent_soft}; color: {t.text_primary}; }}
QFrame#statusBar {{ background-color: {t.bg_sidebar}; border-top: 1px solid {t.border_subtle}; }}
QFrame#statusBar QLabel {{ font-size: {TYPE["caption"]}px; color: {t.text_muted}; }}

/* ---- type ---- */
QLabel[role="pageTitle"] {{ font-size: {TYPE["title"]}px; font-weight: 600; color: {t.text_primary}; }}
QLabel[role="pageSubtitle"] {{ font-size: {TYPE["body"]}px; color: {t.text_muted}; }}
QLabel[role="sectionTitle"] {{ font-size: {TYPE["body"]}px; font-weight: 600; color: {t.text_primary}; }}
QLabel[role="cardTitle"] {{ font-size: {TYPE["body"]}px; font-weight: 600; color: {t.text_primary}; }}
QLabel[role="cardBody"] {{ font-size: {TYPE["body"]}px; color: {t.text_secondary}; }}
QLabel[role="muted"] {{ font-size: {TYPE["small"]}px; color: {t.text_muted}; }}
QLabel[role="mono"] {{ font-family: {mono}; font-size: {TYPE["small"]}px; color: {t.text_secondary}; }}
QLabel[role="emptyTitle"] {{ font-size: {TYPE["subhead"]}px; font-weight: 600; color: {t.text_primary}; }}
QLabel[role="emptyBody"] {{ font-size: {TYPE["body"]}px; color: {t.text_muted}; }}
QLabel a {{ color: {t.accent}; }}

/* ---- surfaces ---- */
QFrame[card="true"] {{ background-color: {t.bg_surface}; border: 1px solid {t.border_subtle}; border-radius: {r_lg}px; }}
QFrame[card="true"]:hover {{ border-color: {t.border_default}; }}
QFrame[panel="true"] {{ background-color: {t.bg_surface}; border: 1px solid {t.border_subtle}; border-radius: {r_lg}px; }}
QFrame[subpanel="true"] {{ background-color: {t.bg_surface_alt}; border: 1px solid {t.border_subtle}; border-radius: {r_md}px; }}
QFrame[banner="true"] {{ border-radius: {r_md}px; border: 1px solid {t.border_default}; background-color: {t.bg_surface_alt}; }}
QFrame[banner="true"][tone="danger"] {{ background-color: {t.danger_soft}; border-color: {t.danger}; }}
QFrame[banner="true"][tone="warning"] {{ background-color: {t.warning_soft}; border-color: {t.warning}; }}
QFrame[banner="true"][tone="success"] {{ background-color: {t.success_soft}; border-color: {t.success}; }}
QFrame[banner="true"][tone="info"] {{ background-color: {t.info_soft}; border-color: {t.accent_border}; }}

/* ---- buttons ---- */
QPushButton, QToolButton {{
    background-color: {t.bg_surface_alt}; color: {t.text_primary};
    border: 1px solid {t.border_default}; border-radius: {r_md}px;
    padding: 5px 12px; font-weight: 500; min-height: 18px;
}}
QPushButton:hover, QToolButton:hover {{ background-color: {t.bg_surface_hover}; border-color: {t.border_strong}; }}
QPushButton:pressed, QToolButton:pressed {{ background-color: {t.bg_input}; }}
QPushButton:focus, QToolButton:focus {{ border-color: {t.accent_border}; }}
QPushButton[variant="primary"] {{
    background-color: {t.accent}; color: {t.text_on_accent}; border: 1px solid {t.accent}; font-weight: 600;
}}
QPushButton[variant="primary"]:focus {{ border-color: {t.text_primary}; }}
QPushButton[variant="primary"]:hover {{ background-color: {t.accent_hover}; border-color: {t.accent_hover}; }}
QPushButton[variant="primary"]:pressed {{ background-color: {t.accent_pressed}; border-color: {t.accent_pressed}; }}
QPushButton[variant="danger"] {{ background-color: transparent; color: {t.danger}; border: 1px solid {t.border_default}; }}
QPushButton[variant="danger"]:hover {{ background-color: {t.danger_soft}; border-color: {t.danger}; }}
QPushButton[variant="ghost"], QPushButton[variant="link"] {{
    background-color: transparent; color: {t.text_secondary}; border: 1px solid transparent; padding: 5px 8px;
}}
QPushButton[variant="ghost"]:hover {{ background-color: {t.bg_surface_hover}; color: {t.text_primary}; }}
QPushButton[variant="link"] {{ color: {t.accent}; padding: 5px 4px; }}
QPushButton[variant="link"]:hover {{ background-color: transparent; color: {t.accent_hover}; }}
QPushButton[segment="true"] {{ background-color: transparent; color: {t.text_secondary}; border: 1px solid transparent; padding: 3px 10px; }}
QPushButton[segment="true"]:hover {{ color: {t.text_primary}; }}
QPushButton[segment="true"][selected="true"] {{ background-color: {t.bg_surface}; color: {t.text_primary}; border-color: {t.border_default}; }}
QFrame[segmented="true"] {{ background-color: {t.bg_surface_alt}; border: 1px solid {t.border_subtle}; border-radius: {r_md + 1}px; }}
QPushButton[size="sm"] {{ padding: 3px 9px; font-size: {TYPE["small"]}px; min-height: 16px; border-radius: {r_sm + 1}px; }}
QPushButton:disabled, QPushButton[variant="primary"]:disabled, QPushButton[variant="danger"]:disabled,
QToolButton:disabled {{
    background-color: {t.bg_surface_alt}; color: {t.text_muted}; border-color: {t.border_subtle};
}}
QPushButton[variant="ghost"]:disabled, QPushButton[variant="link"]:disabled {{
    background-color: transparent; border-color: transparent; color: {t.text_muted};
}}

/* ---- inputs ---- */
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit, QTextEdit {{
    background-color: {t.bg_input}; color: {t.text_primary};
    border: 1px solid {t.border_default}; border-radius: {r_md}px; padding: 5px 9px; min-height: 18px;
}}
QLineEdit:hover, QComboBox:hover {{ border-color: {t.border_strong}; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QPlainTextEdit:focus, QTextEdit:focus {{
    background-color: {t.bg_input_focus}; border-color: {t.accent};
}}
QLineEdit:disabled, QLineEdit:read-only, QComboBox:disabled {{
    background-color: {t.bg_surface_alt}; color: {t.text_muted}; border-color: {t.border_subtle};
}}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background-color: {t.bg_surface}; color: {t.text_primary}; border: 1px solid {t.border_default};
    selection-background-color: {t.accent_soft}; selection-color: {t.text_primary}; outline: none; padding: 4px;
}}
QCheckBox {{ spacing: 8px; color: {t.text_primary}; background: transparent; }}
QCheckBox::indicator {{ width: 14px; height: 14px; border-radius: {r_sm}px; border: 1px solid {t.border_strong}; background-color: {t.bg_input}; }}
QCheckBox::indicator:hover {{ border-color: {t.accent}; }}
QCheckBox::indicator:checked {{ background-color: {t.accent}; border-color: {t.accent}; }}

/* ---- badges ---- */
QLabel[badge="true"] {{ border-radius: {r_sm}px; padding: 1px 7px; font-size: {TYPE["caption"]}px; font-weight: 600; border: none; }}
QLabel[badgeTone="success"] {{ background-color: {t.success_soft}; color: {t.success}; }}
QLabel[badgeTone="warning"] {{ background-color: {t.warning_soft}; color: {t.warning}; }}
QLabel[badgeTone="danger"] {{ background-color: {t.danger_soft}; color: {t.danger}; }}
QLabel[badgeTone="info"] {{ background-color: {t.info_soft}; color: {t.accent}; }}
QLabel[badgeTone="neutral"] {{ background-color: {t.neutral_soft}; color: {t.neutral}; }}

/* ---- scrolling ---- */
QScrollArea {{ background-color: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background-color: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t.scroll_handle}; border-radius: 3px; min-height: 28px; margin: 0 2px; }}
QScrollBar::handle:vertical:hover {{ background: {t.scroll_handle_hover}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {t.scroll_handle}; border-radius: 3px; min-width: 28px; margin: 2px 0; }}
QScrollBar::handle:horizontal:hover {{ background: {t.scroll_handle_hover}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; width: 0; height: 0; }}

/* ---- tables, lists, logs ---- */
QTableWidget, QTableView, QTreeView, QListView, QListWidget {{
    background-color: {t.bg_surface}; alternate-background-color: {t.bg_surface};
    border: 1px solid {t.border_subtle}; border-radius: {r_lg}px; gridline-color: transparent; outline: none;
}}
QTableView::item, QTreeView::item, QListView::item {{ padding: 6px 8px; border-bottom: 1px solid {t.border_subtle}; }}
QTableView::item:hover, QListView::item:hover {{ background-color: {t.bg_surface_hover}; }}
QTableView::item:selected, QListView::item:selected, QTreeView::item:selected {{
    background-color: {t.accent_soft}; color: {t.text_primary};
}}
QHeaderView {{ background-color: transparent; }}
QHeaderView::section {{
    background-color: {t.bg_surface}; color: {t.text_muted}; border: none;
    border-bottom: 1px solid {t.border_subtle}; padding: 7px 8px; font-size: {TYPE["caption"]}px; font-weight: 600;
}}
QTableCornerButton::section {{ background-color: {t.bg_surface}; border: none; }}
QPlainTextEdit#logOutput {{
    background-color: {t.bg_code}; color: {t.text_primary}; border: 1px solid {t.border_subtle};
    border-radius: {r_lg}px; font-family: {mono}; font-size: {TYPE["small"]}px; padding: 8px;
}}
QSplitter::handle {{ background-color: transparent; }}

/* ---- overlays ---- */
QFrame[toast="true"] {{ background-color: {t.bg_surface}; border: 1px solid {t.border_default}; border-radius: {r_lg}px; }}
QFrame[toastTone="success"] {{ border-left: 3px solid {t.success}; }}
QFrame[toastTone="warning"] {{ border-left: 3px solid {t.warning}; }}
QFrame[toastTone="danger"] {{ border-left: 3px solid {t.danger}; }}
QFrame[toastTone="info"] {{ border-left: 3px solid {t.accent}; }}
QToolTip {{
    background-color: {t.bg_surface}; color: {t.text_primary}; border: 1px solid {t.border_default};
    border-radius: {r_md}px; padding: 4px 8px; font-size: {TYPE["small"]}px;
}}
QMenu {{ background-color: {t.bg_surface}; border: 1px solid {t.border_default}; border-radius: {r_lg}px; padding: 4px; }}
QMenu::item {{ padding: 6px 12px; border-radius: {r_sm}px; }}
QMenu::item:selected {{ background-color: {t.bg_surface_hover}; }}
QMenu::separator {{ height: 1px; background: {t.border_subtle}; margin: 4px 6px; }}
QDialog[palette="true"] {{ background-color: {t.bg_surface}; border: 1px solid {t.border_default}; border-radius: {r_xl}px; }}
QProgressBar {{ background-color: {t.bg_surface_alt}; border: none; border-radius: 2px; max-height: 4px; text-align: center; color: transparent; }}
QProgressBar::chunk {{ background-color: {t.accent}; border-radius: 2px; }}
"""
