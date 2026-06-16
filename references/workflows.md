# Workflows (recipes)

Common multi-step tasks. All examples work on bash/zsh and Windows PowerShell
(the `>` redirect and per-command flags are cross-platform; no `jq`/`sed` needed).

## Update a page

```bash
# 1. Pull the current body into a file
python scripts/cli.py get 123456 --content-only > content.html

# 2. Edit content.html in your editor

# 3. Update — version is fetched automatically and HTML is validated first
python scripts/cli.py update 123456 content.html

# 4. Confirm the new version
python scripts/cli.py get 123456 --field version.number
```

Why this is reliable:
- `update` auto-fetches the current version and increments it, so you never hit
  a `409` version conflict. Pass `--version N` only to pin it.
- Validation runs by default; pass `--no-validate --title "..."` to skip it.
- Preview without writing: `update 123456 content.html --dry-run`.

## Create a page

```bash
python scripts/cli.py create DOC "Release notes" notes.html
# nest under a parent page:
python scripts/cli.py create DOC "Sub page" body.html --parent 123456
```

## Find pages, then act on them

```bash
# Find candidates with CQL, inspect the slim JSON
python scripts/cli.py search "space = DOC AND type = page AND text ~ \"deprecated\"" --limit 50

# Pull one page's id/title quickly
python scripts/cli.py get 123456 --field title
```

## Batch update with rate limiting

Confluence rate-limits bursts (`429`). Sleep ~1s between writes.

```bash
for id in 111 222 333; do
  python scripts/cli.py get "$id" --content-only > body.html
  # ...edit body.html (your own transform)...
  python scripts/cli.py update "$id" body.html
  sleep 1
done
```

PowerShell equivalent:

```powershell
foreach ($id in 111,222,333) {
  python scripts/cli.py get $id --content-only > body.html
  # ...edit body.html...
  python scripts/cli.py update $id body.html
  Start-Sleep -Seconds 1
}
```

## Export a page body to disk

```bash
python scripts/cli.py get 123456 --content-only > 123456.html
```

For programmatic loops over many pages, import the client directly — see `api.md`.
