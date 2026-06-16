# Programmatic API (ConfluenceClient)

For scripting beyond the CLI, import `confluence_client.py` directly. It is pure
standard library and does no printing — methods return parsed JSON (dicts/lists)
and raise `ConfluenceError` on non-2xx responses.

```python
import sys; sys.path.insert(0, "scripts")
from confluence_client import ConfluenceClient, ConfluenceError

c = ConfluenceClient()   # reads CONFLUENCE_BASE_URL / CONFLUENCE_BEARER_TOKEN
# or: ConfluenceClient(base_url="https://confluence.example.com/", token="...")

page = c.get_page_by_id("123456")
c.update_page("123456", page["title"], "<p>hi</p>", page["version"]["number"] + 1)
```

## Methods

| Method | Returns / does |
|--------|----------------|
| `verify_connection()` | Current-user dict (`/user/current`) |
| `search_content(cql, limit=25, start=0)` | `{"results", "totalSize", "start"}` |
| `get_page_by_id(page_id, expand="body.storage,space,history,version")` | Page dict |
| `get_page_by_title(title, space_key=None)` | List of matching page dicts |
| `list_spaces(limit=25, start=0, type=None)` | List of space dicts |
| `get_space(space_key)` | Space dict |
| `create_page(space_key, title, content, parent_id=None)` | New page dict |
| `update_page(page_id, title, content, version)` | Updated page dict (`version` is the **new** number) |
| `delete_page(page_id)` | `True` |
| `format_page_url(page_id)` | Browser URL string |
| `request(endpoint, method="GET", data=None, params=None)` | Low level: `{"ok", "status", "data", "error"}`, never raises on HTTP status |

## Notes

- `update_page` expects the **target** version number (current + 1). The CLI's
  `update` command does this increment for you; when calling the method directly,
  add 1 yourself as shown above.
- `request()` is the escape hatch for endpoints not wrapped above. It returns a
  result dict rather than raising, so check `res["ok"]`.
- Set `CONFLUENCE_DEBUG=true` to log each request to stderr.
