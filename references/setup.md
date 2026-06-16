# Setup: get a token & configure

One-time setup. Read this when the user hasn't configured credentials yet, or
when `check-env` / `verify` reports a missing or invalid token.

This tool authenticates with a **Personal Access Token (PAT)**, not a password.

## Get a PAT

1. Log in to your Confluence in a browser.
2. Top-right avatar -> **Settings** -> **Personal Access Tokens**
   (the path may also be avatar -> Profile -> Personal Access Tokens,
   depending on the Confluence version).
3. Click **Create token**, give it a name (e.g. `cli-tool`), optionally set an
   expiry, and create it.
4. **Copy the token immediately** — it cannot be viewed again after you close
   the dialog.
5. If you don't see this option, your admin has disabled PATs — contact them.

> Security: a PAT carries your account's permissions. Never hard-code it,
> never commit it to version control, rotate it periodically, and create it
> with the least privilege you need.

## Set environment variables

Two variables are required: `CONFLUENCE_BASE_URL` (your server) and
`CONFLUENCE_BEARER_TOKEN` (the PAT above).

**Linux / macOS (bash / zsh):**
```bash
export CONFLUENCE_BASE_URL="https://confluence.example.com/"
export CONFLUENCE_BEARER_TOKEN="your-personal-access-token"
# Persist by adding the two lines to ~/.bashrc or ~/.zshrc
```

**Windows PowerShell (current session):**
```powershell
$env:CONFLUENCE_BASE_URL = "https://confluence.example.com/"
$env:CONFLUENCE_BEARER_TOKEN = "your-personal-access-token"
```

**Windows PowerShell (persistent, user environment):**
```powershell
setx CONFLUENCE_BASE_URL "https://confluence.example.com/"
setx CONFLUENCE_BEARER_TOKEN "your-personal-access-token"
# setx affects NEW terminals; reopen the window to pick it up.
```

## Verify

```bash
python scripts/cli.py check-env    # checks Python, both vars, connectivity
python scripts/cli.py verify       # prints the logged-in user
```

Seeing your username means it works. If not, see `troubleshooting.md`.
