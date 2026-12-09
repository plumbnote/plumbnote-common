import json
import os
import unittest
from pathlib import Path
from unittest import mock

from helpers import HomeCase

from plumbnote_common import paths, providers, settings
from plumbnote_common.redact import redact


class PathsTests(HomeCase):
    def test_env_var_wins_over_default(self):
        self.assertEqual(paths.plumbnote_home(), self.home)
        self.assertEqual(paths.providers_path(), self.home / "providers.json")
        self.assertEqual(paths.settings_path(), self.home / "settings.json")
        self.assertEqual(paths.secrets_dir(), self.home / "secrets")

    def test_override_wins_over_env(self):
        other = self.home / "other"
        self.assertEqual(paths.plumbnote_home(other), other)
        self.assertEqual(paths.settings_path(str(other)), other / "settings.json")

    def test_default_is_dot_plumbnote_in_user_home(self):
        with mock.patch.dict(os.environ, {"PLUMBNOTE_HOME": ""}):
            self.assertEqual(paths.plumbnote_home(), Path.home() / ".plumbnote")

    def test_tilde_is_expanded(self):
        with mock.patch.dict(os.environ, {"PLUMBNOTE_HOME": "~/pn"}):
            self.assertEqual(paths.plumbnote_home(), Path.home() / "pn")


class SettingsTests(HomeCase):
    def _write(self, text):
        (self.home / "settings.json").write_text(text, encoding="utf-8")

    def _read(self):
        return json.loads((self.home / "settings.json").read_text(encoding="utf-8"))

    def test_missing_file_reads_empty(self):
        self.assertEqual(settings.read_settings(), {})
        self.assertIsNone(settings.load_theme())

    def test_malformed_and_non_object_read_empty(self):
        for text in ("{nope", "[1, 2]", "\xff"):
            self._write(text)
            self.assertEqual(settings.read_settings(), {}, text)

    def test_bom_is_accepted(self):
        (self.home / "settings.json").write_bytes(b"\xef\xbb\xbf" + b'{"theme": "Light"}')
        self.assertEqual(settings.load_theme(), "light")

    def test_save_merges_and_keeps_unknown_keys(self):
        self._write('{"workspace_root": "C:/w", "theme": "dark", "nested": {"a": 1}}')
        settings.save_theme("light")
        self.assertEqual(self._read(), {"workspace_root": "C:/w", "theme": "light", "nested": {"a": 1}})

    def test_save_adds_no_keys_of_its_own(self):
        settings.save_theme("dark")
        self.assertEqual(self._read(), {"theme": "dark"})
        settings.save_theme("light", extra={"version": 1})
        self.assertEqual(self._read(), {"theme": "light", "version": 1})

    def test_never_clobbers_an_unreadable_file(self):
        self._write("{damaged")
        with self.assertRaises(ValueError):
            settings.save_theme("light")
        self.assertEqual((self.home / "settings.json").read_text(encoding="utf-8"), "{damaged")
        self._write("[1]")
        with self.assertRaises(ValueError):
            settings.update_settings({"x": 1})
        self.assertEqual((self.home / "settings.json").read_text(encoding="utf-8"), "[1]")

    def test_write_is_atomic_and_leaves_no_temp_files(self):
        settings.update_settings({"a": 1})
        settings.update_settings({"b": 2})
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ["settings.json"])
        self.assertEqual(self._read(), {"a": 1, "b": 2})

    def test_failed_write_keeps_the_old_file(self):
        self._write('{"a": 1}')
        with mock.patch("plumbnote_common._atomic.os.replace", side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                settings.update_settings({"a": 2})
        self.assertEqual(self._read(), {"a": 1})
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ["settings.json"])

    def test_a_briefly_locked_target_is_retried(self):
        real = os.replace
        calls = []

        def flaky(src, dst):
            calls.append(dst)
            if len(calls) < 3:
                raise PermissionError("in use")
            real(src, dst)

        with mock.patch("plumbnote_common._atomic.os.replace", side_effect=flaky),                 mock.patch("plumbnote_common._atomic.time.sleep"):
            settings.update_settings({"a": 1})
        self.assertEqual(len(calls), 3)
        self.assertEqual(self._read(), {"a": 1})

    def test_error_message_names_the_problem(self):
        self._write("{bad")
        with self.assertRaisesRegex(ValueError, "Could not read shared settings"):
            settings.save_theme("dark")

    def test_creates_the_home_folder(self):
        target = self.home / "new" / "settings.json"
        settings.save_theme("dark", path=target)
        self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"theme": "dark"})

    def test_theme_vocabulary(self):
        self._write('{"theme": "system"}')
        self.assertIsNone(settings.load_theme())
        self.assertEqual(settings.load_theme(themes=("system", "dark", "light")), "system")
        with self.assertRaises(ValueError):
            settings.save_theme("blue")
        settings.save_theme("system", themes=("system", "dark", "light"))
        self.assertEqual(self._read()["theme"], "system")

    def test_explicit_path_ignores_home(self):
        target = self.home / "elsewhere.json"
        settings.update_settings({"k": "v"}, path=target)
        self.assertEqual(settings.read_settings(path=target), {"k": "v"})
        self.assertFalse((self.home / "settings.json").exists())


class ProvidersTests(HomeCase):
    def _write(self, payload):
        text = payload if isinstance(payload, str) else json.dumps(payload)
        (self.home / "providers.json").write_text(text, encoding="utf-8")

    def test_missing_and_malformed_mean_nothing_configured(self):
        empty = {"version": 1, "providers": {}, "defaults": {}}
        self.assertEqual(providers.read_providers(), empty)
        for text in ("{", "[]", "null", '{"providers": [1], "defaults": 3}'):
            self._write(text)
            self.assertEqual(providers.read_providers(), empty, text)

    def test_contract_file_round_trip_keeps_unknown_entry_fields(self):
        doc = {"version": 1,
               "providers": {"openai": {"enabled": True, "base_url": "https://api.openai.com/v1",
                                        "default_model": "gpt-4.1-mini", "secret": "keyring", "x": 1},
                             "junk": "string"},
               "defaults": {"plumbdoctor": "openai", "bad": 3}}
        self._write(doc)
        got = providers.read_providers()
        self.assertEqual(got["providers"], {"openai": doc["providers"]["openai"]})
        self.assertEqual(got["defaults"], {"plumbdoctor": "openai"})

    def test_bom_and_explicit_path(self):
        target = self.home / "p.json"
        target.write_bytes(b"\xef\xbb\xbf" + json.dumps({"providers": {"groq": {"enabled": True}}}).encode())
        self.assertIn("groq", providers.read_providers(path=target)["providers"])

    def test_select_prefers_the_app_default_when_enabled(self):
        config = {"providers": {"a": {"enabled": True}, "b": {"enabled": True}}, "defaults": {"app": "b"}}
        self.assertEqual(providers.select_provider(config, "app"), ("b", ["a", "b"]))
        self.assertEqual(providers.select_provider(config, "other"), ("a", ["a", "b"]))

    def test_select_ignores_disabled_truthy_and_disallowed(self):
        config = {"providers": {"a": {"enabled": "true"}, "b": {"enabled": False},
                                "c": {"enabled": True}, "sk-123": {"enabled": True}},
                  "defaults": {"app": "b"}}
        self.assertEqual(providers.select_provider(config, "app", allowed=("a", "b", "c")), ("c", ["c"]))
        self.assertEqual(providers.select_provider({"providers": {}}, "app"), (None, []))
        self.assertEqual(providers.select_provider(None, "app"), (None, []))


class RedactTests(unittest.TestCase):
    def test_redacts_every_secret_longest_first(self):
        self.assertEqual(redact("a sk-1 and sk-123", "sk-1", "sk-123"), "a [REDACTED] and [REDACTED]")
        self.assertEqual(redact("x", None, ""), "x")
        self.assertEqual(redact("key k", "k", mask="***"), "***ey ***")
        self.assertEqual(redact("", "k"), "")


if __name__ == "__main__":
    unittest.main()
