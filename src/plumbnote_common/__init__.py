"""Shared Plumbnote home, settings, provider registry and AI-key storage.

Standard library only; ``keyring`` is an optional extra. See README.md for the contract.
"""

from .paths import ENV_VAR, plumbnote_home, providers_path, secrets_dir, settings_path
from .providers import read_providers, select_provider
from .redact import redact
from .secrets import SERVICE, delete_secret, migrate_legacy, read_secret, write_secret
from .settings import load_theme, read_settings, save_theme, update_settings

__version__ = "0.2.1"

__all__ = [
    "ENV_VAR", "SERVICE", "__version__",
    "plumbnote_home", "providers_path", "settings_path", "secrets_dir",
    "read_settings", "update_settings", "load_theme", "save_theme",
    "read_providers", "select_provider",
    "read_secret", "write_secret", "delete_secret", "migrate_legacy",
    "redact",
]
