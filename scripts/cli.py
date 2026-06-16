#!/usr/bin/env python3
"""Confluence CLI - single entry point for all operations.

Usage: python cli.py <command> [options]
Commands: verify, check-env, search, get, update, create, delete,
          spaces, personal, validate-html

Outputs JSON to stdout so it can be piped to jq, but `get --content-only`
and `get --field` let common workflows avoid jq entirely (Windows-friendly).
"""

import argparse
import json
import os
import sys

from confluence_client import ConfluenceClient, ConfluenceError
import html_validator


# ----- output helpers --------------------------------------------------
def dump(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def fail(msg):
    print("Error: " + str(msg), file=sys.stderr)
    sys.exit(1)


def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def read_content(arg):
    """Treat arg as a file path if it exists, else as a literal string."""
    if os.path.isfile(arg):
        return read_text(arg)
    return arg


def _page_url(base_url, page_id):
    return f"{base_url}pages/viewpage.action?pageId={page_id}"


def filter_page_fields(page, is_full=False):
    if is_full:
        return page
    base = os.environ.get("CONFLUENCE_BASE_URL", "")
    out = {
        "id": page.get("id"),
        "title": page.get("title"),
        "type": page.get("type"),
        "status": page.get("status", "current"),
        "url": f"{base}pages/viewpage.action?pageId={page.get('id')}",
    }
    space = page.get("space")
    if space:
        out["space"] = {"key": space.get("key"), "name": space.get("name")}
    history = page.get("history")
    if history:
        created = history.get("createdBy") or {}
        updated = (history.get("lastUpdated") or {}).get("by") or {}
        out["createdBy"] = created.get("displayName") or created.get("username") or ""
        out["lastModifiedBy"] = updated.get("displayName") or updated.get("username") or ""
        out["lastModifiedDate"] = (history.get("lastUpdated") or {}).get("when", "")
    body = (page.get("body") or {}).get("storage", {}).get("value")
    if body:
        import re
        clean = re.sub(r"<[^>]*>", "", body)[:200]
        out["excerpt"] = clean + ("..." if len(body) > 200 else "")
    return out


def filter_space_fields(spaces, is_full=False):
    if is_full:
        return spaces
    base = os.environ.get("CONFLUENCE_BASE_URL", "")
    return [
        {
            "id": s.get("id"),
            "key": s.get("key"),
            "name": s.get("name"),
            "type": s.get("type"),
            "url": f"{base}spaces/{s.get('key')}/overview",
        }
        for s in spaces
    ]


def filter_search_results(result, is_full=False):
    if is_full:
        return result
    return {
        "totalSize": result.get("totalSize", 0),
        "start": result.get("start", 0),
        "results": [filter_page_fields(r, False) for r in result.get("results", [])],
    }


def get_field(obj, path):
    """Extract a dotted path, e.g. 'version.number'. Returns None if missing."""
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        else:
            return None
    return cur


def client():
    return ConfluenceClient()


# ----- commands --------------------------------------------------------
def cmd_verify(_):
    user = client().verify_connection()
    name = user.get("displayName") or user.get("username") or "Unknown"
    print(f"Connected as: {name} ({user.get('username', '')})")


def cmd_check_env(_):
    ok = True
    print(f"Python: {sys.version.split()[0]}")
    if sys.version_info < (3, 8):
        print("  WARNING: Python 3.8+ recommended")

    base = os.environ.get("CONFLUENCE_BASE_URL")
    token = os.environ.get("CONFLUENCE_BEARER_TOKEN")
    if base:
        print(f"CONFLUENCE_BASE_URL: {base}")
    else:
        ok = False
        print("CONFLUENCE_BASE_URL: NOT SET")
    if token:
        if len(token) < 40:
            ok = False
            print(f"CONFLUENCE_BEARER_TOKEN: too short ({len(token)} chars) - may be truncated")
        else:
            print(f"CONFLUENCE_BEARER_TOKEN: set ({len(token)} chars)")
    else:
        ok = False
        print("CONFLUENCE_BEARER_TOKEN: NOT SET")

    if not ok:
        print("\nSet the variables, then re-run. Examples:")
        print('  bash/zsh:    export CONFLUENCE_BASE_URL="https://confluence.example.com/"')
        print('               export CONFLUENCE_BEARER_TOKEN="your-personal-access-token"')
        print('  PowerShell:  $env:CONFLUENCE_BASE_URL = "https://confluence.example.com/"')
        print('               $env:CONFLUENCE_BEARER_TOKEN = "your-personal-access-token"')
        sys.exit(1)

    try:
        user = client().verify_connection()
        print(f"Connection: OK ({user.get('username', '')})")
    except (ConfluenceError, OSError) as e:
        print(f"Connection: FAILED - {e}")
        sys.exit(1)


def cmd_search(a):
    res = client().search_content(a.cql, a.limit)
    dump(filter_search_results(res, a.full))


def cmd_get(a):
    page = client().get_page_by_id(a.id, a.expand)
    if a.content_only:
        sys.stdout.write((page.get("body") or {}).get("storage", {}).get("value", ""))
        return
    if a.field:
        val = get_field(page, a.field)
        print("" if val is None else val)
        return
    dump(page if a.full else filter_page_fields(page, False))


def cmd_update(a):
    c = client()
    content = read_content(a.content)
    print(f"Page {a.id}: {len(content)} chars", file=sys.stderr)

    if not a.no_validate:
        results = html_validator.validate_html(content)
        if results["issues"]:
            print(html_validator.format_issues(results), file=sys.stderr)
            if not a.dry_run:
                fail("HTML validation failed (use --no-validate to skip, "
                     "or fix with: validate-html <file> --fix)")
        else:
            print("HTML validation: OK", file=sys.stderr)

    version = a.version
    title = a.title
    if version is None:
        page = c.get_page_by_id(a.id, "version,title")
        version = page["version"]["number"]
        title = title or page["title"]
        print(f"Current version: {version}, title: {title}", file=sys.stderr)
    if not title:
        fail("Cannot determine title; pass --title")

    new_version = int(version) + 1
    if a.dry_run:
        print(f"[dry-run] would update to version {new_version}", file=sys.stderr)
        print((content[:500] + ("..." if len(content) > 500 else "")), file=sys.stderr)
        return

    result = c.update_page(a.id, title, content, new_version)
    print(f"Updated: version {version} -> {result['version']['number']}", file=sys.stderr)
    print(c.format_page_url(a.id), file=sys.stderr)


def cmd_create(a):
    c = client()
    content = read_content(a.content)
    result = c.create_page(a.space, a.title, content, a.parent)
    print(f"Created: {result['title']} (id {result['id']})", file=sys.stderr)
    print(c.format_page_url(result["id"]), file=sys.stderr)


def cmd_delete(a):
    client().delete_page(a.id)
    print(f"Deleted page {a.id}", file=sys.stderr)


def cmd_spaces(a):
    dump(filter_space_fields(client().list_spaces(), a.full))


def cmd_personal(a):
    c = client()
    user = c.verify_connection()
    username = user.get("username")
    space_key = "~" + username
    res = c.request(
        "/content",
        params={"spaceKey": space_key, "expand": "version,history", "limit": 100},
    )
    if not res["ok"]:
        fail(f"{res['status']} - {res['error']}")
    pages = res["data"].get("results", [])
    pages.sort(
        key=lambda p: (p.get("history") or {}).get("createdDate", ""), reverse=True
    )
    if a.json:
        dump(pages)
        return
    print(f"Personal space {space_key}: {len(pages)} page(s)")
    for i, p in enumerate(pages, 1):
        ver = (p.get("version") or {}).get("number", "?")
        print(f"{i}. {p.get('title')} (id {p.get('id')}, v{ver})")
        print(f"   {_page_url(c.base_url, p.get('id'))}")


def cmd_validate_html(a):
    content = read_text(a.file)
    results = html_validator.validate_html(content)
    print(html_validator.format_issues(results))
    if a.fix and results["fixes"]:
        fixed = html_validator.apply_fixes(content, results["fixes"])
        out = a.output or (os.path.splitext(a.file)[0] + ".fixed.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(fixed)
        print(f"Wrote {len(results['fixes'])} fix(es) to {out}")
        recheck = html_validator.validate_html(fixed)
        if recheck["issues"]:
            print(f"Still {len(recheck['issues'])} issue(s) need manual review.")


# ----- argument parser -------------------------------------------------
def build_parser():
    p = argparse.ArgumentParser(description="Confluence CLI (PAT auth)")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("verify", help="verify connection").set_defaults(func=cmd_verify)
    sub.add_parser("check-env", help="check env & connectivity").set_defaults(func=cmd_check_env)

    s = sub.add_parser("search", help="CQL search")
    s.add_argument("cql")
    s.add_argument("--limit", type=int, default=25)
    s.add_argument("--full", action="store_true")
    s.set_defaults(func=cmd_search)

    s = sub.add_parser("get", help="get a page")
    s.add_argument("id")
    s.add_argument("--full", action="store_true")
    s.add_argument("--expand", default="body.storage,space,history,version")
    s.add_argument("--content-only", action="store_true", help="print storage HTML only")
    s.add_argument("--field", help="print a single dotted field, e.g. version.number")
    s.set_defaults(func=cmd_get)

    s = sub.add_parser("update", help="update a page (auto version + validate)")
    s.add_argument("id")
    s.add_argument("content", help="file path or literal HTML string")
    s.add_argument("--version", type=int, help="current version (default: auto-fetch)")
    s.add_argument("--title")
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--no-validate", action="store_true")
    s.set_defaults(func=cmd_update)

    s = sub.add_parser("create", help="create a page")
    s.add_argument("space")
    s.add_argument("title")
    s.add_argument("content", help="file path or literal HTML string")
    s.add_argument("--parent", help="parent page id")
    s.set_defaults(func=cmd_create)

    s = sub.add_parser("delete", help="delete a page")
    s.add_argument("id")
    s.set_defaults(func=cmd_delete)

    s = sub.add_parser("spaces", help="list spaces")
    s.add_argument("--full", action="store_true")
    s.set_defaults(func=cmd_spaces)

    s = sub.add_parser("personal", help="list personal-space pages")
    s.add_argument("--json", action="store_true")
    s.set_defaults(func=cmd_personal)

    s = sub.add_parser("validate-html", help="validate/fix storage-format HTML")
    s.add_argument("file")
    s.add_argument("--fix", action="store_true")
    s.add_argument("--output")
    s.set_defaults(func=cmd_validate_html)

    return p


def main():
    args = build_parser().parse_args()
    try:
        args.func(args)
    except ConfluenceError as e:
        fail(e)
    except OSError as e:
        fail(e)


if __name__ == "__main__":
    main()
