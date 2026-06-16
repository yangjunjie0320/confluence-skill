"""Confluence REST API client (standard library only, cross-platform).

Configuration via environment variables:
  CONFLUENCE_BASE_URL    e.g. https://confluence.example.com/
  CONFLUENCE_BEARER_TOKEN  a Personal Access Token (PAT)
  CONFLUENCE_DEBUG       set to "true" to print requests

Design: this module only talks to the API and returns data. It never prints
to stdout (the CLI layer does that). Low-level request() does not raise on
HTTP errors; it returns {"ok": False, ...} and lets callers decide.
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


class ConfluenceError(Exception):
    """Raised by high-level methods when the API returns a non-2xx status."""


class ConfluenceClient:
    def __init__(self, base_url=None, token=None, debug=None):
        base = (base_url or os.environ.get("CONFLUENCE_BASE_URL") or "").strip()
        self.token = token or os.environ.get("CONFLUENCE_BEARER_TOKEN")
        if not base or not self.token:
            raise ConfluenceError(
                "CONFLUENCE_BASE_URL and CONFLUENCE_BEARER_TOKEN are required "
                "(set them as environment variables)."
            )
        if not base.startswith(("http://", "https://")):
            base = "https://" + base
        if not base.endswith("/"):
            base += "/"
        self.base_url = base
        self.api_base = base + "rest/api"
        if debug is None:
            debug = os.environ.get("CONFLUENCE_DEBUG") == "true"
        self.debug = debug

    # ----- low level ---------------------------------------------------
    def _debug(self, *args):
        if self.debug:
            print("DEBUG:", *args, file=sys.stderr)

    def request(self, endpoint, method="GET", data=None, params=None):
        """Send a request. Returns {"ok", "status", "data", "error"}.

        Never raises on HTTP status; network errors raise URLError.
        """
        url = self.api_base + "/" + endpoint.lstrip("/")
        if params:
            clean = {k: str(v) for k, v in params.items() if v is not None}
            if clean:
                url += "?" + urllib.parse.urlencode(clean)

        body = json.dumps(data).encode("utf-8") if data is not None else None
        req = urllib.request.Request(url=url, data=body, method=method)
        req.add_header("Authorization", "Bearer " + self.token)
        req.add_header("Accept", "application/json")
        req.add_header("Content-Type", "application/json")

        self._debug(method, url)
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read().decode("utf-8")
                status = resp.getcode()
                return {"ok": True, "status": status, "data": _parse(raw), "error": None}
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            parsed = _parse(raw)
            msg = parsed.get("message") if isinstance(parsed, dict) else raw
            return {"ok": False, "status": e.code, "data": parsed, "error": msg or raw}

    def _ok(self, res, what):
        if not res["ok"]:
            raise ConfluenceError(f"{what} failed: {res['status']} - {res['error']}")
        return res["data"]

    # ----- high level --------------------------------------------------
    def verify_connection(self):
        return self._ok(self.request("/user/current"), "verify connection")

    def search_content(self, cql, limit=25, start=0):
        res = self.request(
            "/content/search", params={"cql": cql, "limit": limit, "start": start}
        )
        data = self._ok(res, "search")
        return {
            "results": data.get("results", []),
            "totalSize": data.get("totalSize", 0),
            "start": data.get("start", 0),
        }

    def get_page_by_id(self, page_id, expand="body.storage,space,history,version"):
        res = self.request(f"/content/{page_id}", params={"expand": expand})
        return self._ok(res, f"get page {page_id}")

    def get_page_by_title(self, title, space_key=None):
        cql = f'title ~ "{title}"'
        if space_key:
            cql += f' AND space = "{space_key}"'
        res = self.request(
            "/content",
            params={"cql": cql, "expand": "body.storage,space,history", "limit": 25},
        )
        return self._ok(res, "search by title").get("results", [])

    def list_spaces(self, limit=25, start=0, type=None):
        params = {"limit": limit, "start": start}
        if type:
            params["type"] = type
        data = self._ok(self.request("/space", params=params), "list spaces")
        # API may return a bare list or an object with "results"
        return data if isinstance(data, list) else data.get("results", [])

    def get_space(self, space_key):
        return self._ok(self.request(f"/space/{space_key}"), f"get space {space_key}")

    def create_page(self, space_key, title, content, parent_id=None):
        payload = {
            "type": "page",
            "title": title,
            "space": {"key": space_key},
            "body": {"storage": {"value": content, "representation": "storage"}},
        }
        if parent_id:
            payload["ancestors"] = [{"id": parent_id}]
        return self._ok(self.request("/content", "POST", payload), "create page")

    def update_page(self, page_id, title, content, version):
        payload = {
            "id": page_id,
            "type": "page",
            "title": title,
            "body": {"storage": {"value": content, "representation": "storage"}},
            "version": {"number": version},
        }
        return self._ok(
            self.request(f"/content/{page_id}", "PUT", payload), "update page"
        )

    def delete_page(self, page_id):
        res = self.request(f"/content/{page_id}", "DELETE")
        if not res["ok"]:
            raise ConfluenceError(
                f"delete page failed: {res['status']} - {res['error']}"
            )
        return True

    def format_page_url(self, page_id):
        return f"{self.base_url}pages/viewpage.action?pageId={page_id}"


def _parse(raw):
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return raw
