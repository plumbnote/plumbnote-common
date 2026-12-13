# plumbnote-common

One copy of the shared-home contract that every Plumb app needs: where the shared files
live, how to read `providers.json`, how to merge into `settings.json`, and where AI keys are
stored. Standard library only; `keyring` is an optional extra.

```
pip install "plumbnote-common[keyring] @ git+https://github.com/plumbnote/plumbnote-common"
```

> The `plumbnote/plumbnote-common` GitHub repository does not exist yet. Until it does,
> install from a local checkout: `pip install -e path/to/plumbnote-common`.

## The contract

| What | Where |
|---|---|
| Shared folder | `$PLUMBNOTE_HOME`, else `~/.plumbnote` |
| Provider registry (written by PlumbCenter, read by the apps) | `<home>/providers.json` |
| Shared desktop settings (any app may write its own keys) | `<home>/settings.json` |
| API key, OS keyring | service `plumbnote`, account `<provider id>` |
| API key, Windows fallback | `<home>/secrets/<provider id>.bin`, a current-user DPAPI blob of the UTF-8 key |
| Read-only legacy names (PlumbCenter before 1.2.0) | keyring `provider.<id>`; files `<id>.dpapi`, `provider.<id>.bin`, `provider.<id>.dpapi` |

`providers.json` never holds a key. A missing or malformed file means "no providers".
`settings.json` writes merge: unknown keys are kept, and a file that cannot be read is
never overwritten.

## API

```python
from plumbnote_common import (
    plumbnote_home, providers_path, settings_path, secrets_dir,       # paths
    read_settings, update_settings, load_theme, save_theme,           # settings.json
    read_providers, select_provider,                                  # providers.json
    read_secret, write_secret, delete_secret, migrate_legacy,         # keys
    redact,
)

config = read_providers()                       # {"version", "providers", "defaults"}; never raises
pid, enabled = select_provider(config, "plumbdoctor", allowed=("openai", "groq"))
key = read_secret(pid, env=("OPENAI_API_KEY",)) # keyring <id>, keyring provider.<id>, DPAPI files, env
save_theme("light")                             # atomic merge into settings.json
migrate_legacy("openai")                        # {"keyring": status, "file": status}
```

`migrate_legacy` never overwrites a different value that is already under the contract
name: it reports `conflict` and leaves both copies. A legacy copy is deleted only once the
contract name is confirmed to hold the same key.

`read_secret(..., keyring_get=..., dpapi_unprotect=...)` takes replacements for the two
OS calls, so apps can keep their own test patch points.

## Design system (0.2.0)

`plumbnote_common.design` holds the shared design tokens: colours for dark and light, each
app's accent, type, spacing, radius and motion. It is pure Python. The Qt layer is an
optional extra:

```
pip install "plumbnote-common[qt]"
```

```python
from plumbnote_common.qt import apply_theme, load_fonts, icon
app = QApplication(sys.argv)
load_fonts()                            # bundled Inter + JetBrains Mono
apply_theme(app, "system", "plumbdoctor")
button.setIcon(icon("refresh-cw", "#8b949e"))
```

See [DESIGN.md](DESIGN.md) for the rules and the Qt vocabulary, and
[docs/ROLLOUT.md](docs/ROLLOUT.md) for the plan to move every app onto it. Fonts (OFL) and
Lucide icons (ISC) ship with their licences in `src/plumbnote_common/assets`.

## Tests

```
python -m unittest discover -s tests -v
```

The Qt tests in `tests/test_design.py` need the `qt` extra and are skipped without it.

Tests use a temporary `PLUMBNOTE_HOME` and a fake keyring; the real keyring module is
hidden from every test. Real-DPAPI tests run on Windows only.

## Licence

MIT. See `LICENSE`.
