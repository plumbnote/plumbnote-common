# Moving the Plumb apps onto plumbnote-common

PlumbDoctor and PlumbStudio are already done, on local branches that are not pushed:

| Repo | Branch | Commit | Suite |
|---|---|---|---|
| plumbdoctor | `refactor/plumbnote-common` | `cac32da` | 279 passed (same as before) |
| plumbstudio | `refactor/plumbnote-common` | `0760918` | 256 passed (same as before) |

Both branches start from `origin/fix/strict-review`. Read their diffs for the pattern used
below. They cannot be pushed until the founder steps at the end are done, because CI would
try to install `plumbnote-common` from a GitHub repository that does not exist yet.

## The pattern (all repos)

1. Branch from the repo's current integration branch: `git switch -c refactor/plumbnote-common`.
2. Add the dependency inside the `[project]` table of `pyproject.toml` (not after
   `[project.urls]`, or TOML puts it in the wrong table):

   ```toml
   dependencies = [
       # NOTE: until github.com/plumbnote/plumbnote-common exists: pip install -e ../plumbnote-common
       "plumbnote-common @ git+https://github.com/plumbnote/plumbnote-common@v0.1.0",
   ]
   ```

   Leave out `@v0.1.0` until that tag exists (the two branches above have no pin yet).
   Keep the repo's own `keyring` extra (or add `plumbnote-common[keyring]`).
3. Set up a test environment: `pip install -e ../plumbnote-common` first, then
   `pip install -e ".[gui,dev]"` (pip then sees the requirement as satisfied).
4. Replace the duplicated code with thin wrappers that call `plumbnote_common`.
   **Keep every public name and every name the tests patch** (`mock.patch.object(module,
   "_keyring_get")` and the like): make the old name a one-line wrapper, and pass it to
   `read_secret(..., keyring_get=lambda a: _keyring_get(a), dpapi_unprotect=lambda b:
   _dpapi_unprotect(b))` so a patch still takes effect. Do not edit tests to fit.
5. Run the full suite offscreen (`QT_QPA_PLATFORM=offscreen python -m pytest -q`) and compare
   the count with the count before the change. Then add one conformance test: write a key
   with `plumbnote_common.write_secret` (DPAPI on Windows, fake keyring elsewhere) and read it
   with the app's own resolver.
6. In CI workflows and installers that run `pip install -e .`, nothing changes once the
   GitHub repository exists. PyInstaller specs need nothing: the package is pure Python and
   imported normally.

What to replace, by API:

| Duplicated code | plumbnote_common |
|---|---|
| `os.environ.get("PLUMBNOTE_HOME")` / `~/.plumbnote` | `paths.plumbnote_home()`, `providers_path()`, `settings_path()`, `secrets_dir()` |
| reading `providers.json` into a dict | `providers.read_providers()` (never raises; BOM accepted) |
| "default for this app, else first enabled" | `providers.select_provider(config, app_id, allowed=...)` |
| merge-write of `settings.json` | `settings.update_settings()` / `save_theme()` (atomic; raises instead of clobbering an unreadable file) |
| keyring `get_password("plumbnote", ...)` | `secrets.keyring_get(account)` |
| ctypes `CryptUnprotectData` / `CryptProtectData` | `secrets.dpapi_unprotect()` / `dpapi_protect()` |
| `secrets/<id>.bin`, `.dpapi`, `provider.<id>` name lists | `secrets.secret_file()`, `secret_file_candidates()`, `account_name()`, `legacy_account_name()` |
| full key lookup | `secrets.read_secret(id, home, env=(...))` |
| store / delete / migrate a key | `secrets.write_secret()`, `delete_secret()`, `migrate_legacy()` |
| `text.replace(key, "***")` | `redact(text, key, mask="***")` |

Decisions the library makes that callers must know:

- `plumbnote_home()` does **not** resolve the path (only `~` is expanded). PlumbCenter and
  PlumbCode resolve today; call `.resolve()` in their wrapper to keep that.
- `read_secret` order: keyring `<id>`, keyring `provider.<id>`, then (Windows only) the files
  `<id>.bin`, `<id>.dpapi`, `provider.<id>.bin`, `provider.<id>.dpapi`, then env vars.
- `update_settings` adds no keys of its own. PlumbCenter wants `"version": 1`; pass it in
  `save_theme(..., extra={"version": 1})`.
- Theme vocabularies differ on purpose (UI code is not unified): pass `themes=` to
  `load_theme` / `save_theme`. Apps that need "missing" and "malformed" to mean different
  things (PlumbDoctor, PlumbScout) keep their own theme reader and use only `settings_path()`.

## plumbscout

Files: `plumbscout/providers.py` (423 lines), `plumbscout/ui/plumbnote_watcher.py` (104).

- `default_providers_path()` and `default_settings_path()` become `providers_path()` /
  `settings_path()`.
- `load_theme_preference()` returns `"dark"` for a missing file (PlumbDoctor returns None).
  Keep the function and its rule; only swap the path.
- The provider parser accepts several legacy shapes (lists, bare mappings, `type` aliases).
  `read_providers()` keeps only the contract shape, so keep the local parser and reuse only
  the path helpers. PlumbScout reads no keys today, so `secrets` is not needed.
- The watcher stays (Qt code is not shared).
- Gotcha: `requires-python = ">=3.10"`; the library needs 3.11, so raise it to `>=3.11` (the family minimum).
- Gotcha from the review: the GUI tests write to the real QSettings store. Unrelated, but
  watch for it when the suite is run on a developer machine.

## plumbgate

Files: `plumbgate/paths.py` (60 lines), `plumbgate/gui/context.py` (329),
`plumbgate/providers.py` (reads `plumbnote_dir`).

- `paths.plumbnote_dir()` becomes a wrapper around `plumbnote_home()`. Keep
  `ENV_PLUMBNOTE_HOME` exported; tests and docs refer to it.
- `gui/context.py` writes PlumbGate's **own** settings file (`_save_settings`, its own path),
  not the shared `settings.json`, which it only reads. Do not move that writer to
  `update_settings` unless the target is the shared file; the read of PlumbCenter's theme can
  use `load_theme(path=..., themes=("system", "dark", "light"))` with the `auto`/`default`
  aliases mapped locally first.
- PlumbGate reads names and models only, never keys: no `secrets` use.
- Gotcha: `requires-python = ">=3.9"` (raise to `>=3.11`, the family minimum) and the GUI tests live in `tests_gui/`; run both
  `tests` and `tests_gui` offscreen.

## plumbcode

Files: `src/plumbcode/plumbcenter.py` (330 lines); callers in `doctor.py`, `trust.py`,
`wizard.py`, `cli.py`.

- `plumbnote_home()` and `default_providers_path()` become wrappers (keep `.resolve()`).
  `DEFAULT_PLUMBCENTER_PATH` is computed at import time and ignores `PLUMBNOTE_HOME`; check
  whether anything still uses it before deciding to keep it.
- `has_plumbcenter_secret()` checks existence only and treats a non-empty file as a key
  without decrypting it. Keep that (it must never hold the key): build its candidate list
  from `secret_file_candidates()` and its account list from `account_name()` /
  `legacy_account_name()`; it already takes a `keyring_module` argument, which maps onto
  `keyring_get(..., keyring_module=...)`.
- `load_plumbcenter_providers()` accepts list shapes and vendor aliases; keep the parser,
  use `read_providers()` only if those shapes can be dropped (they cannot without a
  behaviour change).
- Gotcha: `tests/test_plumbcenter_sync.py` (20 references) pins the lookup order and file
  names; it must pass unchanged.

## plumbcenter

Files: `plumbcenter/providers/secrets.py`, `plumbcenter/providers/store.py`,
`plumbcenter/shared_settings.py`; `plumbnote_home` is also imported by `discovery.py`,
`providers/history.py` and `providers/__init__.py`.

PlumbCenter is the only writer, so it moves last and needs the most care.

- `store.plumbnote_home` and `secrets._home` become one wrapper:
  `plumbnote_common.plumbnote_home(override).resolve()`. Keep `plumbnote_home` exported from
  `plumbcenter.providers`.
- Keep the `SecretBackend` protocol and the `MemoryBackend` / `KeyringBackend` /
  `DpapiFileBackend` classes (tests and the GUI use them). Inside them call
  `dpapi_protect` / `dpapi_unprotect`, `secret_file()` and `keyring_usable()`.
  `DpapiFileBackend.get` must still raise when a blob cannot be decrypted (the library's
  `dpapi_unprotect` returns None instead; turn None into the old OSError).
- `ProviderStore._read_secret` migrates `provider.<id>` on read. It works on any backend;
  `secrets.migrate_legacy` works on the real keyring and the files. Either keep the store's
  version, or call `migrate_legacy` once at start-up and drop the per-read migration. Both
  copy the legacy key only when the contract name is empty, so a newer key is never
  overwritten.
- `shared_settings.save_theme` returns False on failure and, when `settings.json` cannot be
  read, **overwrites it** with `{"version": 1, "theme": ...}`, erasing other apps' keys.
  `update_settings` refuses instead. Keep the boolean API (catch `ValueError`/`OSError`,
  return False), and accept that a damaged file is now left alone: this is a behaviour
  change, so add a test and a CHANGELOG line.
- `_safe_filename` raises on an unusable name; `safe_filename` returns None.
  `secret_file()` raises ValueError, which matches.
- Gotcha: `tests/test_shared_settings_and_bundle.py` and `tests/test_strict_review.py`
  reference these internals heavily (16 and 14 references); keep the names.
- Gotcha: the founder's untracked `.claude/`, `AGENTS.md`, `CLAUDE.md` in the PlumbCenter
  folder must never be staged; add files by explicit path.

## Founder steps

1. Create the GitHub repository `plumbnote/plumbnote-common` (public, MIT, empty, no
   template). Enable the same branch protection and private vulnerability reporting as the
   app repos.
2. Push the local repo: `git -C plumbnote-common remote add origin
   https://github.com/plumbnote/plumbnote-common.git` then `git push -u origin main`.
   CI (`.github/workflows/ci.yml`) runs the tests on Ubuntu, Windows and macOS with Python
   3.11 to 3.13.
3. Tag the first version: `git tag -a v0.1.0 -m "plumbnote-common 0.1.0"` and
   `git push origin v0.1.0`. The version in `pyproject.toml` and `__init__.py` is `0.1.0`.
4. Optional: publish to PyPI (trusted publisher, as for the apps). Then the apps can depend
   on `plumbnote-common>=0.1,<0.2` instead of a git URL, which also works for pipx installs
   and offline wheels.
5. Pin the apps: change each app's requirement to `@v0.1.0` (git) or a version range (PyPI),
   then push the two branches above and open them as draft PRs. Merge each after its
   `fix/strict-review` PR, since they are built on top of it.
6. Migrate the other four repos with the steps above, PlumbCenter last.
