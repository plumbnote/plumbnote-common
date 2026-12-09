import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock


class PasswordDeleteError(Exception):
    """Same class name keyring.errors uses for "not there"."""


class _Backend:
    pass


class FakeKeyring:
    """In-memory stand-in for the keyring module. Never touches the OS store."""

    def __init__(self, data=None, backend=None):
        self.data = dict(data or {})
        self.backend = backend if backend is not None else _Backend()
        self.calls = []

    def get_keyring(self):
        return self.backend

    def get_password(self, service, account):
        self.calls.append(("get", service, account))
        return self.data.get((service, account))

    def set_password(self, service, account, value):
        self.calls.append(("set", service, account))
        self.data[(service, account)] = value

    def delete_password(self, service, account):
        self.calls.append(("delete", service, account))
        if (service, account) not in self.data:
            raise PasswordDeleteError("not found")
        del self.data[(service, account)]


def fake_protect(data):
    """Reversible stand-in for DPAPI; a random-looking prefix like the real blobs."""
    return b"BLOB" + os.urandom(4) + data[::-1]


def fake_unprotect(blob):
    if not blob.startswith(b"BLOB"):
        return None
    return blob[8:][::-1]


class HomeCase(unittest.TestCase):
    """A temp PLUMBNOTE_HOME per test, with the real keyring module hidden."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = mock.patch.dict(os.environ, {"PLUMBNOTE_HOME": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        # A test that forgets to pass a fake keyring must never reach the real one.
        hide = mock.patch.dict("sys.modules", {"keyring": None})
        hide.start()
        self.addCleanup(hide.stop)
