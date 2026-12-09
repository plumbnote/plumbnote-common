"""Provider API keys: OS keyring, Windows DPAPI file fallback, environment variables.

Contract names (PlumbCenter ``docs/PROVIDERS-CONTRACT.md``):

- keyring: service ``plumbnote``, account ``<id>`` (for example ``openai``);
- DPAPI fallback: ``<PLUMBNOTE_HOME>/secrets/<id>.bin``, a current-user CryptProtectData
  blob of the UTF-8 key.

Names used before PlumbCenter 1.2.0 are read, never written: keyring account
``provider.<id>`` and the files ``<id>.dpapi``, ``provider.<id>.bin``,
``provider.<id>.dpapi``. :func:`migrate_legacy` moves them to the contract names.

Nothing here logs, prints or puts a key in an exception message.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional

from .paths import PathLike, secrets_dir

SERVICE = "plumbnote"
LEGACY_PREFIX = "provider."
FILE_SUFFIX = ".bin"
LEGACY_FILE_SUFFIX = ".dpapi"

KeyringGet = Callable[[str], Optional[str]]
Unprotect = Callable[[bytes], Optional[bytes]]


# -- names ---------------------------------------------------------------------------------

def account_name(provider_id: str) -> str:
    """Keyring account (and DPAPI file stem) under the contract: the bare id."""
    return provider_id


def legacy_account_name(provider_id: str) -> str:
    return LEGACY_PREFIX + provider_id


def safe_filename(name: str) -> Optional[str]:
    """``name`` with every character outside ``[A-Za-z0-9._-]`` turned into ``_``.

    Leading and trailing dots and underscores are dropped, so a name can never leave the
    secrets folder. None when nothing usable is left (PlumbCenter's ``_safe_filename``).
    """
    slug = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in str(name)).strip("._")
    return slug or None


def secret_file(provider_id: str, home: Optional[PathLike] = None) -> Path:
    """``secrets/<id>.bin``. Raises ValueError for an id with no usable file name."""
    stem = safe_filename(account_name(provider_id))
    if stem is None:
        raise ValueError("invalid provider id for a secret file")
    return secrets_dir(home) / (stem + FILE_SUFFIX)


def legacy_secret_files(provider_id: str, home: Optional[PathLike] = None) -> List[Path]:
    """Older file names, most recent first. Empty for an id with no usable file name."""
    stem = safe_filename(account_name(provider_id))
    if stem is None:
        return []
    folder = secrets_dir(home)
    legacy = LEGACY_PREFIX + stem
    return [folder / (stem + LEGACY_FILE_SUFFIX), folder / (legacy + FILE_SUFFIX),
            folder / (legacy + LEGACY_FILE_SUFFIX)]


def secret_file_candidates(provider_id: str, home: Optional[PathLike] = None) -> List[Path]:
    """Contract file first, then the legacy ones."""
    try:
        first = [secret_file(provider_id, home)]
    except ValueError:
        return []
    return first + legacy_secret_files(provider_id, home)


# -- keyring --------------------------------------------------------------------------------

def _import_keyring() -> Any:
    try:
        import keyring  # optional extra: plumbnote-common[keyring]
    except ImportError:
        return None
    return keyring


def keyring_get(account: str, service: str = SERVICE, keyring_module: Any = None) -> Optional[str]:
    """The stripped value, or None when missing, empty, or the keyring is unusable. Never raises."""
    kr = keyring_module if keyring_module is not None else _import_keyring()
    getter = getattr(kr, "get_password", None)
    if not callable(getter):
        return None
    try:
        value = getter(service, account)
    except Exception:  # locked, no backend, D-Bus down: same as no key
        return None
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def keyring_usable(keyring_module: Any = None) -> bool:
    """True when a real keyring backend is active (not keyring's fail or null backend)."""
    kr = keyring_module if keyring_module is not None else _import_keyring()
    if kr is None:
        return False
    try:
        backend = kr.get_keyring()
    except Exception:
        return False
    name = type(backend).__name__.lower()
    module = type(backend).__module__ or ""
    return not ("fail" in name or name == "nullkeyring" or module.endswith(".null"))


# -- DPAPI ----------------------------------------------------------------------------------

_CRYPTPROTECT_UI_FORBIDDEN = 0x01  # never CRYPTPROTECT_LOCAL_MACHINE: current user only


def _crypt(data: bytes, protect: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p

    buffer = ctypes.create_string_buffer(data, len(data))
    blob_in = DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    blob_out = DATA_BLOB()
    if protect:
        ok = crypt32.CryptProtectData(ctypes.byref(blob_in), "plumbnote", None, None, None,
                                      _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(blob_out))
    else:
        ok = crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, None, None, None,
                                        _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(blob_out))
    if not ok:
        raise OSError("CryptProtectData failed" if protect else "CryptUnprotectData failed")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def dpapi_protect(data: bytes) -> bytes:
    """Encrypt for the current Windows user. Raises OSError off Windows or on failure."""
    if sys.platform != "win32":
        raise OSError("DPAPI is only available on Windows")
    return _crypt(data, protect=True)


def dpapi_unprotect(blob: bytes) -> Optional[bytes]:
    """Decrypt a current-user blob; None off Windows or on any failure."""
    if not blob or sys.platform != "win32":
        return None
    try:
        return _crypt(blob, protect=False)
    except Exception:
        return None


def decode_secret(raw: Any) -> Optional[str]:
    """Decrypted bytes as a stripped key. UTF-8 (BOM allowed) or UTF-16-LE (PowerShell).

    None when empty or undecodable. A str is accepted as it is.
    """
    if isinstance(raw, str):
        text = raw
    elif isinstance(raw, (bytes, bytearray)):
        try:
            text = bytes(raw).decode("utf-16-le" if b"\x00" in raw else "utf-8-sig")
        except UnicodeDecodeError:
            return None
    else:
        return None
    text = text.lstrip("﻿").rstrip("\x00").strip()
    return text or None


def _read_file_key(path: Path, unprotect: Unprotect) -> Optional[str]:
    try:
        if not path.is_file():
            return None
        blob = path.read_bytes()
    except OSError:
        return None
    try:
        return decode_secret(unprotect(blob))
    except Exception:
        return None


# -- read / write / delete ------------------------------------------------------------------

def read_secret(
    provider_id: str,
    home: Optional[PathLike] = None,
    *,
    env: Iterable[str] = (),
    keyring_get: KeyringGet = None,  # type: ignore[assignment]
    dpapi_unprotect: Unprotect = None,  # type: ignore[assignment]
    legacy: bool = True,
) -> Optional[str]:
    """The key for ``provider_id``, or None. Never raises.

    Order: keyring ``<id>``, keyring ``provider.<id>``, then on Windows the DPAPI files from
    :func:`secret_file_candidates`, then each environment variable in ``env``.
    ``keyring_get(account)`` and ``dpapi_unprotect(blob)`` replace the real calls (tests,
    or an app keeping its own patch points). ``legacy=False`` skips the old names.
    """
    kr_get = keyring_get or _keyring_get_default
    unprotect = dpapi_unprotect or _dpapi_unprotect_default
    accounts = [account_name(provider_id)]
    if legacy:
        accounts.append(legacy_account_name(provider_id))
    for account in accounts:
        try:
            value = decode_secret(kr_get(account))
        except Exception:
            value = None
        if value:
            return value
    if sys.platform == "win32":
        files = secret_file_candidates(provider_id, home)
        for path in files if legacy else files[:1]:
            value = _read_file_key(path, unprotect)
            if value:
                return value
    for name in env:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return None


def _keyring_get_default(account: str) -> Optional[str]:
    return keyring_get(account)


def _dpapi_unprotect_default(blob: bytes) -> Optional[bytes]:
    return dpapi_unprotect(blob)


def write_secret(
    provider_id: str,
    value: str,
    home: Optional[PathLike] = None,
    *,
    keyring_module: Any = None,
    protect: Callable[[bytes], bytes] = None,  # type: ignore[assignment]
) -> str:
    """Store a key under the contract name; returns ``"keyring"`` or ``"dpapi"``.

    Uses the keyring when a real backend works, else (Windows) the DPAPI file. Old copies
    under the legacy names are removed afterwards, best effort. Raises RuntimeError when no
    store is available or the write fails; the message never contains the key.
    """
    text = str(value).strip()
    if not text:
        raise ValueError("empty key")
    kr = keyring_module if keyring_module is not None else _import_keyring()
    if keyring_usable(kr):
        try:
            kr.set_password(SERVICE, account_name(provider_id), text)
        except Exception:
            raise RuntimeError("keyring write failed") from None
        kind = "keyring"
    elif protect is not None or sys.platform == "win32":
        path = secret_file(provider_id, home)
        try:
            blob = (protect or dpapi_protect)(text.encode("utf-8"))
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_bytes(blob)
            os.replace(tmp, path)
        except Exception:
            raise RuntimeError("DPAPI write failed") from None
        kind = "dpapi"
    else:
        raise RuntimeError("no secret store: install the keyring extra")
    _delete_legacy(provider_id, home, kr)
    return kind


def _keyring_delete(kr: Any, account: str) -> None:
    deleter = getattr(kr, "delete_password", None)
    if not callable(deleter):
        return
    try:
        deleter(SERVICE, account)
    except Exception as exc:
        if exc.__class__.__name__ != "PasswordDeleteError":  # "not there" is fine
            raise RuntimeError("keyring delete failed") from None


def _unlink(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def _delete_legacy(provider_id: str, home: Optional[PathLike], kr: Any) -> None:
    try:
        if kr is not None:
            _keyring_delete(kr, legacy_account_name(provider_id))
        for path in legacy_secret_files(provider_id, home):
            _unlink(path)
    except Exception:  # best effort: the new key is already saved
        pass


def delete_secret(provider_id: str, home: Optional[PathLike] = None, *, keyring_module: Any = None) -> None:
    """Remove the key under every name, contract and legacy. Raises RuntimeError on failure."""
    kr = keyring_module if keyring_module is not None else _import_keyring()
    if kr is not None:
        for account in (account_name(provider_id), legacy_account_name(provider_id)):
            _keyring_delete(kr, account)
    try:
        for path in secret_file_candidates(provider_id, home):
            _unlink(path)
    except OSError:
        raise RuntimeError("could not delete the key file") from None


# -- migration ------------------------------------------------------------------------------

NOTHING = "nothing"        # no legacy copy
MIGRATED = "migrated"      # moved to the contract name
DUPLICATE = "duplicate"    # contract name already held the same key; legacy copy removed
CONFLICT = "conflict"      # contract name holds a different key; both left untouched
FAILED = "failed"          # could not complete; legacy copy left in place


def migrate_legacy(
    provider_id: str,
    home: Optional[PathLike] = None,
    *,
    keyring_module: Any = None,
    dpapi_unprotect: Unprotect = None,  # type: ignore[assignment]
) -> Dict[str, str]:
    """Move a key saved under a legacy name to the contract name.

    Never overwrites a different value already under the contract name (that one is
    newer): such cases report ``conflict`` and change nothing. A legacy copy is deleted
    only after the contract name is confirmed to hold the same key.
    Returns ``{"keyring": status, "file": status}``.
    """
    kr = keyring_module if keyring_module is not None else _import_keyring()
    return {
        "keyring": _migrate_keyring(provider_id, kr),
        "file": _migrate_files(provider_id, home, dpapi_unprotect or _dpapi_unprotect_default),
    }


def _migrate_keyring(provider_id: str, kr: Any) -> str:
    if kr is None:
        return NOTHING
    old_account, new_account = legacy_account_name(provider_id), account_name(provider_id)
    old = keyring_get(old_account, keyring_module=kr)
    if old is None:
        return NOTHING
    current = keyring_get(new_account, keyring_module=kr)
    if current is not None and current != old:
        return CONFLICT
    try:
        status = DUPLICATE
        if current is None:
            kr.set_password(SERVICE, new_account, old)
            if keyring_get(new_account, keyring_module=kr) != old:
                return FAILED
            status = MIGRATED
        _keyring_delete(kr, old_account)
        return status
    except Exception:
        return FAILED


def _migrate_files(provider_id: str, home: Optional[PathLike], unprotect: Unprotect) -> str:
    try:
        target = secret_file(provider_id, home)
    except ValueError:
        return NOTHING
    legacy = [p for p in legacy_secret_files(provider_id, home) if p.is_file()]
    if not legacy:
        return NOTHING
    try:
        if not target.exists():
            os.replace(legacy[0], target)  # same blob, same user: a rename is enough
            status = MIGRATED
            legacy = legacy[1:]
        else:
            status = DUPLICATE
        current = _read_file_key(target, unprotect)
        for path in legacy:
            # DPAPI blobs of the same key differ byte for byte, so compare the plain text.
            same = path.read_bytes() == target.read_bytes() or (
                current is not None and _read_file_key(path, unprotect) == current)
            if same:
                _unlink(path)
            else:
                status = CONFLICT
        return status
    except OSError:
        return FAILED
