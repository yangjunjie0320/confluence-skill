---
name: confluence
description: "Interact with a Confluence server via its REST API using a Bearer Token (Personal Access Token). Use whenever the user wants to search, read, create, update, or delete Confluence pages, list spaces, export page content, batch-edit wiki pages, or validate Confluence storage-format HTML — even if they don't name the CLI explicitly. Server URL is configurable via environment variables. Cross-platform (Linux/macOS/Windows), Python standard library only."
version: 1.0.0
---

# Confluence CLI

A single Python CLI for a Confluence server, authenticated with a Personal
Access Token (PAT). **No third-party dependencies** (Python 3.8+ standard
library only) and **cross-platform** (Linux / macOS / Windows).

The CLI prints JSON to stdout but also extracts fields directly
(`get --field`, `get --content-only`), so common workflows need no `jq`/`sed`.

## Setup (first use)

Requires two environment variables, `CONFLUENCE_BASE_URL` and
`CONFLUENCE_BEARER_TOKEN`. If they aren't set, or `check-env` reports a problem,
follow **`references/setup.md`** (create a PAT; set the vars on bash/zsh and
Windows PowerShell).

```bash
python scripts/cli.py check-env    # checks Python, both vars, connectivity
python scripts/cli.py verify       # prints the logged-in user
```

## Subcommands

Entry point is `python scripts/cli.py <command>`. Full options, flags, and
examples are in **`references/commands.md`** (or `<command> --help`).

- **Read** — `verify`, `check-env`, `search`, `get`, `spaces`, `personal`
- **Write** — `create`, `update`, `delete`
- **HTML** — `validate-html`

The two non-obvious conveniences worth remembering: `get --content-only` prints
the raw body HTML (pipe to a file to edit), and `update` auto-fetches and
increments the version so you never hit a `409` conflict.

## Most common task

```bash
python scripts/cli.py get 123456 --content-only > content.html   # 1. pull body
# 2. edit content.html
python scripts/cli.py update 123456 content.html                 # 3. validate + push
python scripts/cli.py get 123456 --field version.number          # 4. confirm
```

For create / batch-edit / search-and-act / export recipes, see
**`references/workflows.md`**.

## Reference docs

Read the relevant file when the task calls for it:

- **`references/setup.md`** — get a PAT, configure environment variables (one-time).
- **`references/commands.md`** — every subcommand's flags and examples.
- **`references/workflows.md`** — multi-step recipes (update, create, batch, export).
- **`references/api.md`** — import `ConfluenceClient` for scripting beyond the CLI.
- **`references/troubleshooting.md`** — error codes, debug logging, rate limits,
  and why storage-format HTML is strict.

## Layout

```
confluence-skill/
├── SKILL.md            # this index
├── references/         # setup, commands, workflows, api, troubleshooting
└── scripts/
    ├── cli.py                # entry point: all subcommands, I/O, filtering
    ├── confluence_client.py  # ConfluenceClient: REST API (urllib, no printing)
    └── html_validator.py     # storage-format HTML validate/fix
```
