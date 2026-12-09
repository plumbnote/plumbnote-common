"""Read ``<PLUMBNOTE_HOME>/providers.json`` (written by PlumbCenter, read by every app).

Contract (PlumbCenter ``docs/PROVIDERS-CONTRACT.md``)::

    {"version": 1,
     "providers": {"openai": {"enabled": true, "base_url": "...", "default_model": "...",
                              "secret": "keyring"}},
     "defaults": {"plumbdoctor": "openai"}}

A missing or malformed file means "no providers configured". Unknown fields are kept
as they are. The API key is never in this file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .paths import PathLike, providers_path

SECRET_METHODS = ("keyring", "dpapi")


def empty_config() -> Dict[str, Any]:
    return {"version": 1, "providers": {}, "defaults": {}}


def read_providers(home: Optional[PathLike] = None, *, path: Optional[PathLike] = None) -> Dict[str, Any]:
    """The file as ``{"version", "providers", "defaults"}``. Never raises.

    ``providers`` keeps only object entries; ``defaults`` keeps only string-to-string pairs.
    A BOM (from Windows editors and PowerShell) is accepted.
    """
    target = Path(path) if path is not None else providers_path(home)
    try:
        data = json.loads(target.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        return empty_config()
    if not isinstance(data, dict):
        return empty_config()
    providers = data.get("providers")
    defaults = data.get("defaults")
    version = data.get("version", 1)
    return {
        "version": version if isinstance(version, int) and not isinstance(version, bool) else 1,
        "providers": {
            str(k): v for k, v in providers.items() if isinstance(v, dict)
        } if isinstance(providers, dict) else {},
        "defaults": {
            k: v for k, v in defaults.items() if isinstance(k, str) and isinstance(v, str)
        } if isinstance(defaults, dict) else {},
    }


def select_provider(
    config: Any,
    app_id: str,
    allowed: Optional[Iterable[str]] = None,
) -> Tuple[Optional[str], List[str]]:
    """Return ``(provider_id, enabled_ids)`` for ``app_id``.

    Enabled means ``"enabled": true`` exactly. With ``allowed``, ids outside it are ignored.
    The pick is ``defaults[app_id]`` when it is enabled, else the first enabled id.
    ``(None, [])`` when nothing is enabled.
    """
    providers = config.get("providers") if isinstance(config, dict) else None
    if not isinstance(providers, dict):
        return None, []
    allow = None if allowed is None else set(allowed)
    enabled = [
        pid for pid, entry in providers.items()
        if (allow is None or pid in allow) and isinstance(entry, dict) and entry.get("enabled") is True
    ]
    if not enabled:
        return None, []
    defaults = config.get("defaults")
    preferred = defaults.get(app_id) if isinstance(defaults, dict) else None
    return (preferred if preferred in enabled else enabled[0]), enabled
