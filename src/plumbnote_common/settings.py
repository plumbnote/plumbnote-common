"""Shared desktop settings in ``<PLUMBNOTE_HOME>/settings.json``.

Every key belongs to some Plumbnote app. A write merges the caller's keys into the file
and keeps all the others. If the existing file cannot be read, nothing is written:
overwriting it would erase the other apps' settings. The file never holds secrets.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Sequence

from ._atomic import write_json_atomic
from .paths import PathLike, settings_path

THEMES = ("dark", "light")


def _target(home: Optional[PathLike], path: Optional[PathLike]) -> Path:
    return Path(path) if path is not None else settings_path(home)


def _read_strict(target: Path) -> Dict[str, Any]:
    if not target.exists():
        return {}
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:  # ValueError covers bad JSON and bad UTF-8
        raise ValueError(f"could not read shared settings {target}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"shared settings {target} is not a JSON object")
    return data


def read_settings(home: Optional[PathLike] = None, *, path: Optional[PathLike] = None) -> Dict[str, Any]:
    """The parsed file, or ``{}`` when it is missing, unreadable or not an object. Never raises."""
    try:
        return _read_strict(_target(home, path))
    except ValueError:
        return {}


def update_settings(
    changes: Mapping[str, Any],
    home: Optional[PathLike] = None,
    *,
    path: Optional[PathLike] = None,
) -> Path:
    """Merge ``changes`` into the file atomically, keeping every other key.

    Raises ValueError (and writes nothing) when the existing file cannot be read,
    OSError when the write fails. Returns the path written.
    """
    target = _target(home, path)
    data = _read_strict(target)
    data.update(changes)
    write_json_atomic(target, data)
    return target


def load_theme(
    home: Optional[PathLike] = None,
    *,
    path: Optional[PathLike] = None,
    themes: Sequence[str] = THEMES,
) -> Optional[str]:
    """The shared theme, lower-cased, if it is one of ``themes``; else None."""
    raw = read_settings(home, path=path).get("theme")
    if isinstance(raw, str):
        value = raw.strip().lower()
        if value in themes:
            return value
    return None


def save_theme(
    theme: str,
    home: Optional[PathLike] = None,
    *,
    path: Optional[PathLike] = None,
    themes: Sequence[str] = THEMES,
    extra: Optional[Mapping[str, Any]] = None,
) -> Path:
    """Write ``theme`` (plus any ``extra`` keys) with :func:`update_settings`."""
    value = str(theme).strip().lower()
    if value not in themes:
        raise ValueError(f"unsupported theme {theme!r}; expected one of {tuple(themes)}")
    changes: Dict[str, Any] = dict(extra or {})
    changes["theme"] = value
    return update_settings(changes, home, path=path)
