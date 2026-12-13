# Plumbnote design system

One look for every Plumb desktop app: understated, technical, desktop-first. Neutral
surfaces, one accent per app, 1px borders instead of shadows, and type that does the work.
PlumbCenter is the reference app; its screenshots show every rule below in use.

```python
import sys
from PySide6.QtWidgets import QApplication
from plumbnote_common import qt as pn

app = QApplication(sys.argv)
pn.load_fonts()                                # bundled Inter + JetBrains Mono
pn.apply_theme(app, "system", app_id="plumbgate")   # before building widgets
pn.watch_system_theme(app, lambda: pn.apply_theme(app, "system", app_id="plumbgate"))
```

`pip install "plumbnote-common[qt]"` adds PySide6. `plumbnote_common.design` (the tokens) is
pure Python and needs nothing.

## Tokens (`plumbnote_common.design`)

| Group | Values |
|---|---|
| Themes | `dark`, `light`, `system` (follows the OS; `qt.resolve_theme`) |
| Type | Inter: 11 caption, 12 small, **13 body**, 15 subhead, 18 title, 22 display; weights 400/500/600. JetBrains Mono 12 for code and logs |
| Space | 2, 4, 8, 12, 16, 24, 32, 48 (4 px grid) |
| Radius | 4 badges, 6 controls, 8 cards and panels, 12 dialogs |
| Motion | 120 / 180 / 240 ms, state changes only (hover, toasts, spinner) |
| Control height | 24 small, 30 default, 36 large |
| Sidebar | 208 px |

`palette(theme, app_id)` returns a `Palette`: the neutral surfaces, borders and text of the
theme, the status colours (success, warning, danger, neutral, each with a `_soft` tint), and
the app's accent with derived `accent_hover`, `accent_pressed`, `accent_soft`,
`accent_border` and `text_on_accent`.

### Accents

Each app keeps its own accent; the rest of the palette is shared. Light-theme accents are
deeper so they reach 4.5:1 on white.

| App | Dark theme | Light theme |
|---|---|---|
| PlumbCenter | `#79ccf3` | `#0a6c9e` |
| PlumbDoctor | `#34d399` | `#047857` |
| PlumbCheck | `#38bdf8` | `#0369a1` |
| PlumbCode | `#a5b4fc` | `#4f46e5` |
| PlumbGate | `#fcd34d` | `#975a06` |
| PlumbScout | `#dbcf77` | `#6f6214` |
| PlumbStudio | `#c4b5fd` | `#6d28d9` |
| PlumbBridge | `#5eead4` | `#0f766e` |

`tests/test_design.py` fails if any accent, text or status colour drops below WCAG AA (4.5:1)
on the surfaces it is used on.

### Rules

* The accent marks the one thing to do next on a screen (primary button), the current place
  (active nav item, selected segment) and focus. Never decoration, never large fills.
* Status is a soft tint with coloured text, no border. Red means something is wrong *now*.
* Destructive buttons are quiet until hovered; they always ask first.
* Icons are Lucide at 16 px with a 1.75 stroke, tinted `text_muted`, or `accent` when active.
* Every list or page has an empty state (icon, one-line title, one line of help, at most one
  action), a loading state (spinner in the header, no fake data, no actions until the data is
  known) and an error state (an inline `Banner` with Retry that stays until it is resolved).
* Sentence case for titles and buttons ("Check for updates", not "Check For Updates").

## Qt vocabulary (`plumbnote_common.qt`)

The stylesheet styles widgets by object name and dynamic property, so apps do not write QSS:

| Purpose | Use |
|---|---|
| Shell | `QFrame#sidebar`, `QLabel#brandTitle`, `QPushButton[navItem=true][active=true]`, `QFrame#statusBar` |
| Text | `QLabel[role=pageTitle\|pageSubtitle\|sectionTitle\|cardTitle\|cardBody\|muted\|mono]` |
| Surfaces | `QFrame[card=true]`, `QFrame[panel=true]`, `QFrame[subpanel=true]` |
| Buttons | `QPushButton[variant=primary\|danger\|ghost\|link]`, `[size=sm]` |
| Segmented control | `QFrame[segmented=true]` holding `QPushButton[segment=true][selected=true]` |
| Status | `QLabel[badge=true][badgeTone=success\|warning\|danger\|info\|neutral]` |
| Logs | `QPlainTextEdit#logOutput` |
| Toasts | `QFrame[toast=true][toastTone=...]` |

Components in `plumbnote_common.qt.widgets`: `EmptyState`, `Banner`, `Spinner`. Icons:
`qt.icon(name, color)` and `qt.icon_pixmap(...)` for the Lucide subset in
`assets/icons` (`qt.icon_names()`). To add an icon, copy its SVG from Lucide unchanged.

## Assets and licences

| Asset | Licence | Source |
|---|---|---|
| Inter 4.1 (Regular, Medium, SemiBold) | SIL OFL 1.1, `assets/fonts/LICENSE-Inter-OFL.txt` | github.com/rsms/inter |
| JetBrains Mono 2.304 (Regular) | SIL OFL 1.1, `assets/fonts/LICENSE-JetBrainsMono-OFL.txt` | github.com/JetBrains/JetBrainsMono |
| Lucide 1.91 icons (subset) | ISC, `assets/icons/LICENSE-lucide.txt` | lucide.dev |

PyInstaller builds need `--collect-data plumbnote_common` so the fonts, icons and licence
files ship inside the exe folder.

## Shared theme setting

`settings.json` may now hold `"theme": "system"`. `settings.load_theme()` still accepts only
dark and light by default, so an app that has not adopted the design system ignores
`"system"` and keeps its own theme. Apps on the design system pass
`themes=design.THEMES`.
