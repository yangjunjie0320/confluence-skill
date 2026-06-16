# Troubleshooting & storage-format notes

Read this when a command fails, returns an error code, or when editing page
bodies (storage format) needs care.

## Error codes

| Code | Meaning | What to do |
|------|---------|------------|
| 401 | Token invalid or expired | Re-create the PAT; see `setup.md` |
| 403 | No permission for this resource | Check the token's account has access to the space/page |
| 404 | Page or space not found | Verify the id / space key |
| 409 | Version conflict | Re-fetch the version. `update` handles this automatically by fetching current version and incrementing |
| 429 | Too many requests | You're being rate-limited — add a delay (see below) |
| timeout / connection refused | Wrong `CONFLUENCE_BASE_URL`, network, or proxy | Check the URL and your network/proxy |

## Debug logging

Print each request to stderr:

```bash
# bash/zsh
export CONFLUENCE_DEBUG=true
# PowerShell
$env:CONFLUENCE_DEBUG = "true"
```

## Rate limiting (batch updates)

When updating many pages in a loop, sleep ~1s between requests to avoid `429`.
See `workflows.md` ("Batch update with rate limiting") for a ready-made loop.

## Confluence storage format & HTML validation

Page bodies use Confluence "storage format" — XHTML with `ac:` macros (e.g.
`<ac:structured-macro>`, `<ac:parameter>`). It is strict; small mistakes break
rendering. Common breakages:

- Malformed headings: `<h3.1.>` should be `<h3>`
- Tag typos: `<h4kt>` should be `<h4>`
- Macro attribute typos: `fanc-name=` should be `ac:name=`
- Unclosed `ac:*` tags

Validate (and optionally auto-fix the mechanical ones) before updating:

```bash
python scripts/cli.py validate-html content.html            # report only
python scripts/cli.py validate-html content.html --fix      # writes content.fixed.html
python scripts/cli.py validate-html content.html --fix --output fixed.html
```

`--fix` repairs the mechanical typos above; structural problems (genuinely
unclosed tags) are reported for manual review rather than guessed at. The
`update` command runs this validation by default and refuses to push content
with issues unless you pass `--no-validate`.
