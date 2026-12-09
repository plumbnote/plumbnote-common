import os
import sys
import unittest
from unittest import mock

from helpers import FakeKeyring, HomeCase, fake_protect, fake_unprotect

from plumbnote_common import secrets as s

ON_WINDOWS = sys.platform == "win32"


class NamesTests(HomeCase):
    def test_contract_and_legacy_names(self):
        self.assertEqual(s.SERVICE, "plumbnote")
        self.assertEqual(s.account_name("openai"), "openai")
        self.assertEqual(s.legacy_account_name("openai"), "provider.openai")
        self.assertEqual(s.secret_file("openai"), self.home / "secrets" / "openai.bin")
        self.assertEqual([p.name for p in s.secret_file_candidates("openai")],
                         ["openai.bin", "openai.dpapi", "provider.openai.bin", "provider.openai.dpapi"])

    def test_ids_cannot_walk_out_of_the_secrets_folder(self):
        self.assertEqual(s.safe_filename("my llm"), "my_llm")
        self.assertEqual(s.safe_filename("../outside"), "outside")
        self.assertEqual(s.safe_filename("z.ai"), "z.ai")
        for bad in ("..", ".", "", "._"):
            self.assertIsNone(s.safe_filename(bad))
            with self.assertRaises(ValueError):
                s.secret_file(bad)
            self.assertEqual(s.secret_file_candidates(bad), [])
        for path in s.secret_file_candidates("../../etc/passwd"):
            self.assertEqual(path.parent, self.home / "secrets")


class KeyringReadTests(HomeCase):
    def test_contract_account_first(self):
        kr = FakeKeyring({("plumbnote", "openai"): " sk-new ", ("plumbnote", "provider.openai"): "sk-old"})
        self.assertEqual(s.read_secret("openai", keyring_get=lambda a: s.keyring_get(a, keyring_module=kr)), "sk-new")
        self.assertEqual(kr.calls, [("get", "plumbnote", "openai")])

    def test_legacy_account_is_read(self):
        kr = FakeKeyring({("plumbnote", "provider.openai"): "sk-old"})
        get = lambda a: s.keyring_get(a, keyring_module=kr)  # noqa: E731
        self.assertEqual(s.read_secret("openai", keyring_get=get), "sk-old")
        self.assertIsNone(s.read_secret("openai", keyring_get=get, legacy=False))

    def test_default_uses_the_keyring_module(self):
        kr = FakeKeyring({("plumbnote", "groq"): "gsk"})
        with mock.patch.dict(sys.modules, {"keyring": kr}):
            self.assertEqual(s.read_secret("groq"), "gsk")

    def test_broken_or_missing_keyring_is_no_key(self):
        class Broken:
            def get_password(self, *_):
                raise RuntimeError("locked")

        self.assertIsNone(s.keyring_get("openai", keyring_module=Broken()))
        self.assertIsNone(s.keyring_get("openai"))  # module hidden by HomeCase
        self.assertIsNone(s.read_secret("openai"))
        self.assertIsNone(s.read_secret("openai", keyring_get=lambda a: 1 / 0))

    def test_empty_values_are_skipped(self):
        kr = FakeKeyring({("plumbnote", "openai"): "  ", ("plumbnote", "provider.openai"): "sk-old"})
        self.assertEqual(s.read_secret("openai", keyring_get=lambda a: s.keyring_get(a, keyring_module=kr)), "sk-old")

    def test_env_fallback_last(self):
        with mock.patch.dict(os.environ, {"A_KEY": " ", "B_KEY": "env-key"}):
            self.assertEqual(s.read_secret("openai", env=("A_KEY", "B_KEY")), "env-key")
            self.assertEqual(s.read_secret("openai", env=("B_KEY",), keyring_get=lambda a: "kr"), "kr")


class FileReadTests(HomeCase):
    def setUp(self):
        super().setUp()
        (self.home / "secrets").mkdir()
        win = mock.patch.object(sys, "platform", "win32")
        win.start()
        self.addCleanup(win.stop)

    def _file(self, name, key):
        (self.home / "secrets" / name).write_bytes(fake_protect(key.encode("utf-8")))

    def _read(self, pid="openai", **kw):
        return s.read_secret(pid, keyring_get=lambda a: None, dpapi_unprotect=fake_unprotect, **kw)

    def test_contract_file_wins_over_legacy_files(self):
        for name, key in (("provider.openai.dpapi", "k4"), ("provider.openai.bin", "k3"),
                          ("openai.dpapi", "k2")):
            self._file(name, key)
            self.assertEqual(self._read(), key)
        self._file("openai.bin", "k1")
        self.assertEqual(self._read(), "k1")
        (self.home / "secrets" / "openai.bin").unlink()
        self.assertIsNone(self._read(legacy=False))

    def test_keyring_wins_over_files(self):
        self._file("openai.bin", "file")
        self.assertEqual(s.read_secret("openai", keyring_get=lambda a: "kr", dpapi_unprotect=fake_unprotect), "kr")

    def test_undecryptable_file_is_skipped(self):
        (self.home / "secrets" / "openai.bin").write_bytes(b"garbage")
        self._file("openai.dpapi", "older")
        self.assertEqual(self._read(), "older")

    def test_utf16_and_bom_payloads(self):
        self.assertEqual(s.decode_secret("sk".encode("utf-16-le")), "sk")
        self.assertEqual(s.decode_secret(b"\xef\xbb\xbfsk\n"), "sk")
        self.assertIsNone(s.decode_secret(b""))
        self.assertIsNone(s.decode_secret(None))
        self.assertIsNone(s.decode_secret(b"\xff\xfe\xfa"))

    def test_files_are_not_read_off_windows(self):
        self._file("openai.bin", "k1")
        with mock.patch.object(sys, "platform", "linux"):
            self.assertIsNone(self._read())

    def test_home_argument(self):
        other = self.home / "other"
        (other / "secrets").mkdir(parents=True)
        (other / "secrets" / "openai.bin").write_bytes(fake_protect(b"there"))
        self.assertEqual(self._read(home=other), "there")


class WriteDeleteTests(HomeCase):
    def test_writes_keyring_under_the_bare_id_and_drops_legacy(self):
        kr = FakeKeyring({("plumbnote", "provider.openai"): "old"})
        self.assertEqual(s.write_secret("openai", " sk-new ", keyring_module=kr), "keyring")
        self.assertEqual(kr.data, {("plumbnote", "openai"): "sk-new"})

    def test_falls_back_to_dpapi_file_when_keyring_is_a_fail_backend(self):
        class FailKeyring:
            pass

        kr = FakeKeyring(backend=FailKeyring())
        (self.home / "secrets").mkdir()
        (self.home / "secrets" / "openai.dpapi").write_bytes(b"old")
        kind = s.write_secret("openai", "sk-file", keyring_module=kr, protect=fake_protect)
        self.assertEqual(kind, "dpapi")
        self.assertEqual(sorted(p.name for p in (self.home / "secrets").iterdir()), ["openai.bin"])
        blob = (self.home / "secrets" / "openai.bin").read_bytes()
        self.assertEqual(fake_unprotect(blob), b"sk-file")
        self.assertNotIn(b"sk-file", blob)
        self.assertFalse(any(c[0] == "set" for c in kr.calls))

    def test_no_store_is_an_error_without_the_key(self):
        with mock.patch.object(sys, "platform", "linux"):
            with self.assertRaises(RuntimeError) as caught:
                s.write_secret("openai", "sk-secret")
        self.assertNotIn("sk-secret", str(caught.exception))
        with self.assertRaises(ValueError):
            s.write_secret("openai", "  ", keyring_module=FakeKeyring())

    def test_keyring_failure_message_hides_the_key(self):
        class Boom(FakeKeyring):
            def set_password(self, *a):
                raise RuntimeError("could not store sk-secret")

        with self.assertRaises(RuntimeError) as caught:
            s.write_secret("openai", "sk-secret", keyring_module=Boom())
        self.assertNotIn("sk-secret", str(caught.exception))
        self.assertIsNone(caught.exception.__cause__)

    def test_delete_removes_every_name(self):
        kr = FakeKeyring({("plumbnote", "openai"): "a", ("plumbnote", "provider.openai"): "b",
                          ("plumbnote", "groq"): "keep"})
        (self.home / "secrets").mkdir()
        for name in ("openai.bin", "openai.dpapi", "provider.openai.bin", "groq.bin"):
            (self.home / "secrets" / name).write_bytes(b"x")
        s.delete_secret("openai", keyring_module=kr)
        s.delete_secret("openai", keyring_module=kr)  # nothing left: still fine
        self.assertEqual(kr.data, {("plumbnote", "groq"): "keep"})
        self.assertEqual([p.name for p in (self.home / "secrets").iterdir()], ["groq.bin"])


class MigrationTests(HomeCase):
    def test_keyring_legacy_is_moved(self):
        kr = FakeKeyring({("plumbnote", "provider.openai"): "sk-old"})
        self.assertEqual(s.migrate_legacy("openai", keyring_module=kr)["keyring"], s.MIGRATED)
        self.assertEqual(kr.data, {("plumbnote", "openai"): "sk-old"})
        self.assertEqual(s.migrate_legacy("openai", keyring_module=kr)["keyring"], s.NOTHING)

    def test_a_different_newer_keyring_value_is_never_overwritten(self):
        kr = FakeKeyring({("plumbnote", "provider.openai"): "sk-old", ("plumbnote", "openai"): "sk-new"})
        self.assertEqual(s.migrate_legacy("openai", keyring_module=kr)["keyring"], s.CONFLICT)
        self.assertEqual(kr.data[("plumbnote", "openai")], "sk-new")
        self.assertEqual(kr.data[("plumbnote", "provider.openai")], "sk-old")

    def test_same_keyring_value_drops_the_duplicate(self):
        kr = FakeKeyring({("plumbnote", "provider.openai"): "sk", ("plumbnote", "openai"): "sk"})
        self.assertEqual(s.migrate_legacy("openai", keyring_module=kr)["keyring"], s.DUPLICATE)
        self.assertEqual(kr.data, {("plumbnote", "openai"): "sk"})

    def test_keyring_that_does_not_keep_the_value_keeps_the_legacy_copy(self):
        class Forgetful(FakeKeyring):
            def set_password(self, service, account, value):
                self.calls.append(("set", service, account))

        kr = Forgetful({("plumbnote", "provider.openai"): "sk-old"})
        self.assertEqual(s.migrate_legacy("openai", keyring_module=kr)["keyring"], s.FAILED)
        self.assertEqual(kr.data, {("plumbnote", "provider.openai"): "sk-old"})

    def test_legacy_file_is_renamed_to_the_contract_name(self):
        (self.home / "secrets").mkdir()
        blob = fake_protect(b"sk-old")
        (self.home / "secrets" / "provider.openai.dpapi").write_bytes(blob)
        result = s.migrate_legacy("openai", dpapi_unprotect=fake_unprotect)
        self.assertEqual(result, {"keyring": s.NOTHING, "file": s.MIGRATED})
        self.assertEqual((self.home / "secrets" / "openai.bin").read_bytes(), blob)
        self.assertEqual([p.name for p in (self.home / "secrets").iterdir()], ["openai.bin"])

    def test_newer_contract_file_is_never_overwritten(self):
        (self.home / "secrets").mkdir()
        new, old = fake_protect(b"sk-new"), fake_protect(b"sk-old")
        (self.home / "secrets" / "openai.bin").write_bytes(new)
        (self.home / "secrets" / "openai.dpapi").write_bytes(old)
        result = s.migrate_legacy("openai", dpapi_unprotect=fake_unprotect)
        self.assertEqual(result["file"], s.CONFLICT)
        self.assertEqual((self.home / "secrets" / "openai.bin").read_bytes(), new)
        self.assertEqual((self.home / "secrets" / "openai.dpapi").read_bytes(), old)

    def test_same_key_in_a_legacy_file_is_removed(self):
        (self.home / "secrets").mkdir()
        (self.home / "secrets" / "openai.bin").write_bytes(fake_protect(b"sk"))
        (self.home / "secrets" / "provider.openai.bin").write_bytes(fake_protect(b"sk"))  # different bytes
        self.assertEqual(s.migrate_legacy("openai", dpapi_unprotect=fake_unprotect)["file"], s.DUPLICATE)
        self.assertEqual([p.name for p in (self.home / "secrets").iterdir()], ["openai.bin"])

    def test_undecryptable_legacy_file_is_kept(self):
        (self.home / "secrets").mkdir()
        (self.home / "secrets" / "openai.bin").write_bytes(fake_protect(b"sk"))
        (self.home / "secrets" / "openai.dpapi").write_bytes(b"garbage")
        self.assertEqual(s.migrate_legacy("openai", dpapi_unprotect=fake_unprotect)["file"], s.CONFLICT)
        self.assertTrue((self.home / "secrets" / "openai.dpapi").exists())

    def test_nothing_to_do(self):
        self.assertEqual(s.migrate_legacy("openai"), {"keyring": s.NOTHING, "file": s.NOTHING})
        self.assertEqual(s.migrate_legacy("..")["file"], s.NOTHING)


@unittest.skipUnless(ON_WINDOWS, "DPAPI is Windows only")
class RealDpapiTests(HomeCase):
    def test_round_trip_through_the_contract_file(self):
        kind = s.write_secret("openai", "sk-real-dpapi", keyring_module=FakeKeyring(backend=type("FailKeyring", (), {})()))
        self.assertEqual(kind, "dpapi")
        blob = (self.home / "secrets" / "openai.bin").read_bytes()
        self.assertNotIn(b"sk-real-dpapi", blob)
        self.assertEqual(s.read_secret("openai"), "sk-real-dpapi")

    def test_protect_unprotect(self):
        self.assertEqual(s.dpapi_unprotect(s.dpapi_protect(b"abc")), b"abc")
        self.assertIsNone(s.dpapi_unprotect(b"not a blob"))


@unittest.skipIf(ON_WINDOWS, "checks the non-Windows behaviour")
class NoDpapiTests(unittest.TestCase):
    def test_dpapi_is_refused_off_windows(self):
        with self.assertRaises(OSError):
            s.dpapi_protect(b"x")
        self.assertIsNone(s.dpapi_unprotect(b"x"))


if __name__ == "__main__":
    unittest.main()
