"""Where the shared Plumbnote files live.

The folder is ``$PLUMBNOTE_HOME`` when that is set, else ``~/.plumbnote``. Paths are not
resolved, so callers get back exactly the folder they configured.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Union

PathLike = Union[str, "os.PathLike[str]"]

ENV_VAR = "PLUMBNOTE_HOME"
PROVIDERS_FILE = "providers.json"
SETTINGS_FILE = "settings.json"
SECRETS_DIR = "secrets"


def plumbnote_home(override: Optional[PathLike] = None) -> Path:
    """``override``, else ``$PLUMBNOTE_HOME``, else ``~/.plumbnote``."""
    if override is not None:
        return Path(override).expanduser()
    env = os.environ.get(ENV_VAR)
    if env:
        return Path(env).expanduser()
    return Path.home() / ".plumbnote"


def providers_path(home: Optional[PathLike] = None) -> Path:
    return plumbnote_home(home) / PROVIDERS_FILE


def settings_path(home: Optional[PathLike] = None) -> Path:
    return plumbnote_home(home) / SETTINGS_FILE


def secrets_dir(home: Optional[PathLike] = None) -> Path:
    return plumbnote_home(home) / SECRETS_DIR
