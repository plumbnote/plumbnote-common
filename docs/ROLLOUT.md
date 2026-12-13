# Design system rollout plan

A proposal. Nothing in this document has been done yet, except PlumbCenter.

PlumbCenter is the reference app (`plumbnote/plumbcenter`, branch
`design/plumbnote-design-system`). It shows the full pattern: a thin
`gui/theme.py` over `plumbnote_common.design`, the shared stylesheet, Lucide
icons, bundled fonts, `EmptyState` / `Banner` / `Spinner` and a System theme.

## What each app is today

Checked in the local checkouts on 2026-12-13.

| App | UI | Own theme code | Accent (dark / light) |
|---|---|---|---|
| PlumbDoctor | PySide6 desktop (`plumbdoctor/gui`) | `theme.py`, 282 lines | `#79ccf3` / `#0a6c9e` (same as PlumbCenter, see open decisions) |
| PlumbScout | PySide6 desktop (`plumbscout/ui`) | `theme.py`, 366 lines | `#dbcf77` / `#6f6214` |
| PlumbStudio | PySide6 desktop (`plumbstudio/ui`) | `theme.py`, 296 lines, plus `icons.py` | `#c4b5fd` / `#6d28d9` |
| PlumbGate | PySide6 desktop (`plumbgate/gui`) | `theme.py`, 231 lines, plus `icons.py` | `#fcd34d` / `#975a06` |
| PlumbCode | Terminal CLI only (`ui.py`, ANSI, standard library) | none | `#a5b4fc` / `#4f46e5` (catalogue tile only) |
| PlumbBridge | MCP stdio server, no UI | none | `#5eead4` / `#0f766e` (catalogue tile only) |

All four desktop apps already use PySide6-Essentials and have a command
palette. So the migration is a theme swap, not a rewrite.

## Order

1. **PlumbGate** first. It is the smallest theme (231 lines) and has a page
   structure like PlumbCenter (`gui/pages`, `gui/widgets`), so it is a good
   test of the recipe on a second app.
2. **PlumbDoctor**. Settle its accent first (it collides with PlumbCenter).
3. **PlumbStudio**. Its `icons.py` maps onto Lucide.
4. **PlumbScout**. The largest theme. Its panels (diff, schema mapper) need
   `bg_code` and mono tokens, which already exist.
5. **PlumbCode** and **PlumbBridge**. No desktop UI, so nothing to migrate.
   Only their accent is used, for the PlumbCenter catalogue tile. If PlumbCode
   ever colours terminal output, it can take ANSI colours from
   `design.APP_ACCENTS` without a Qt dependency (`design.py` is pure Python).

## Recipe per app (one PR each)

1. Depend on `plumbnote-common[qt]>=0.2.0`.
2. Replace the body of `theme.py` with `design.palette(theme, APP_ID)` and
   `plumbnote_common.qt.style.build_stylesheet`. Keep the module's public
   names, so callers don't change (PlumbCenter kept `get_tokens`,
   `build_stylesheet`, `normalize_theme` and `ThemeTokens`).
3. Call `load_fonts()`, `apply_theme(app, theme, APP_ID)` and
   `watch_system_theme(...)` once at startup, before building widgets. Drop any
   `font-family` fallback list from the app's own stylesheet: a list makes Qt
   scan every installed font (~0.8 s).
4. Move inline `setStyleSheet` calls to the shared vocabulary (`role`,
   `variant`, `tone` properties). Check this with a grep for `setStyleSheet(`.
5. Replace hand-drawn icons with `plumbnote_common.qt.icon(name, color)`.
6. Add `EmptyState`, `Banner` and `Spinner` wherever a list can be empty,
   loading or failed.
7. Add `"system"` to the app's accepted themes
   (`load_theme(..., themes=design.THEMES)`).
8. In PyInstaller builds, add `--collect-data plumbnote_common`.
9. Capture before and after screenshots of every page in both themes at
   1280x800 and 900x600, and measure startup with the same harness as
   PlumbCenter (`docs/PERFORMANCE_AUDIT.md` there). Ship only if startup is no
   slower.

Estimated effort: one focused session per desktop app, mostly step 4.

## Rust or Tauri?

Not recommended, on the evidence measured so far. On PlumbCenter (see
`plumbcenter/docs/PERFORMANCE_AUDIT.md`), the startup time went to:

- a full scan of the installed fonts (~0.8 s), caused by a `font-family`
  fallback list in the stylesheet and fixed by naming one bundled family;
- keyring backend discovery (~0.6–0.9 s), fixed by loading it lazily;
- Python imports and building widgets for pages that aren't shown yet.

None of these is rendering or language speed. Each was fixed in Python for a
few lines of code. A Tauri rewrite would cost a second UI stack (web front
end, Rust shell) for every app and would re-implement the shared key-storage
and settings contracts. It would buy little that these fixes did not.

Revisit this only if a profiled app shows a bottleneck that Python can't fix:
for example sustained CPU in rendering, or a memory ceiling. Profile each app
with the same harness during its rollout PR. That gives the data this
decision needs.

## Open decisions

- PlumbDoctor's accent (sky, the same as PlumbCenter) against its emerald
  catalogue tile.
- PlumbScout's accent (gold) against its pink catalogue tile.
- Publishing `plumbnote-common` 0.2.0 to PyPI. PlumbCenter's next PyPI or
  installer release depends on it.
