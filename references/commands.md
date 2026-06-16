# Command reference

Full options for every subcommand. Run `python scripts/cli.py <command> --help`
for the authoritative argument list.

JSON commands print to stdout (pipe to `jq` if you like). Action commands
(`create` / `update` / `delete`) print progress to stderr. All file I/O is UTF-8.

## Read

| Command | Purpose |
|---------|---------|
| `verify` | Print the logged-in user; confirms the token works |
| `check-env` | Check Python version, both env vars, and connectivity |
| `search <cql> [--limit N] [--full]` | CQL search; slim JSON by default, `--full` for raw API response |
| `get <id> [--full] [--expand E] [--content-only] [--field PATH]` | Fetch a page (see below) |
| `spaces [--full]` | List spaces |
| `personal [--json]` | List pages in your personal space (human-readable, or `--json`) |

### `get` options

- (no flag) — slim JSON: id, title, space, author, excerpt.
- `--full` — the complete API response.
- `--expand` — Confluence expand string (default `body.storage,space,history,version`).
- `--content-only` — print just the storage-format body HTML (no JSON). Ideal for
  piping into a file to edit.
- `--field PATH` — print a single dotted field, e.g. `version.number` or `title`.
  Avoids needing `jq`.

```bash
python scripts/cli.py get 123456 --field version.number     # -> 7
python scripts/cli.py get 123456 --content-only > body.html
```

## Write

| Command | Purpose |
|---------|---------|
| `create <space> <title> <content> [--parent ID]` | Create a page. `content` is a file path or literal HTML string |
| `update <id> <content> [--version N] [--title T] [--dry-run] [--no-validate]` | Update a page (see below) |
| `delete <id>` | Delete a page |

### `update` options

- `content` — a file path or a literal HTML string.
- `--version N` — pin the current version. Omit it to auto-fetch and increment
  (recommended; avoids `409` conflicts).
- `--title T` — change the title. Required only when `--no-validate` is set and
  the title can't be inferred.
- `--dry-run` — show what would happen (including the target version) without writing.
- `--no-validate` — skip storage-format HTML validation.

## HTML

| Command | Purpose |
|---------|---------|
| `validate-html <file> [--fix] [--output OUT]` | Validate storage-format HTML; `--fix` writes a repaired copy (default `<file>.fixed.html`, or `--output`) |

See `troubleshooting.md` for what validation catches and why storage format is strict.
