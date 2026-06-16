"""Confluence Storage-Format HTML validator / fixer.

Importable (used by cli.py `update` and `validate-html`) and pure-stdlib.

validate_html(content) -> {"issues": [...], "fixes": [...]}
apply_fixes(content, fixes) -> str
format_issues(results) -> str
"""

import re

# Paired tags: count opens vs closes to detect unbalanced nesting.
_PAIRS = [
    ("h1", re.compile(r"<h1>"), re.compile(r"</h1>")),
    ("h2", re.compile(r"<h2>"), re.compile(r"</h2>")),
    ("h3", re.compile(r"<h3>"), re.compile(r"</h3>")),
    ("h4", re.compile(r"<h4>"), re.compile(r"</h4>")),
    ("ac:structured-macro", re.compile(r"<ac:structured-macro[^>]*>"),
     re.compile(r"</ac:structured-macro>")),
    ("ac:parameter", re.compile(r"<ac:parameter[^>]*>"),
     re.compile(r"</ac:parameter>")),
    ("ac:plain-text-body", re.compile(r"<ac:plain-text-body>"),
     re.compile(r"</ac:plain-text-body>")),
]

# Format errors: regex -> replacement (str or callable on the match text).
_FORMAT = [
    ("malformed heading <hN.n.>", re.compile(r"<h\d+\.\d+\."),
     lambda m: "<h%s>" % re.search(r"\d+", m).group(0)),
    ("typo <h4kt>", re.compile(r"<h4kt>"), "<h4>"),
    ("ac:parameter not closed before plain-text-body",
     re.compile(r"<ac:parameter[^>]*<ac:plain-text-body"),
     lambda m: m.replace("<ac:plain-text-body", "><ac:plain-text-body>")),
    ("attribute typo fanc-name",
     re.compile(r"<ac:structured-macro[^>]*\sfanc-name="),
     lambda m: m.replace("fanc-name", "ac:name")),
]


def validate_html(content):
    issues = []
    fixes = []
    stack = []  # list of (tag, line) still open

    for i, line in enumerate(content.split("\n")):
        line_num = i + 1

        for name, regex, repl in _FORMAT:
            for m in regex.finditer(line):
                text = m.group(0)
                fixed = repl(text) if callable(repl) else repl
                issues.append({"line": line_num, "type": "format_error",
                               "name": name, "text": text, "fix": fixed})
                fixes.append({"line": line_num, "text": text, "replacement": fixed})

        for name, open_re, close_re in _PAIRS:
            for _ in open_re.findall(line):
                stack.append((name, line_num))
            for _ in close_re.findall(line):
                for j in range(len(stack) - 1, -1, -1):
                    if stack[j][0] == name:
                        stack.pop(j)
                        break

    for name, line_num in stack:
        issues.append({"line": line_num, "type": "unclosed_tag",
                       "name": name, "text": "tag not closed", "fix": None})

    return {"issues": issues, "fixes": fixes}


def apply_fixes(content, fixes):
    lines = content.split("\n")
    for fix in sorted(fixes, key=lambda f: f["line"]):
        idx = fix["line"] - 1
        if 0 <= idx < len(lines):
            lines[idx] = lines[idx].replace(fix["text"], fix["replacement"], 1)
    return "\n".join(lines)


def format_issues(results):
    issues = results["issues"]
    fixes = results["fixes"]
    if not issues:
        return "OK: no HTML issues found."
    out = ["Found %d issue(s):" % len(issues)]
    for it in issues[:50]:
        line = "  line %d: %s [%s]" % (it["line"], it["name"], it["type"])
        if it["text"] and it["text"] != "tag not closed":
            line += " text=%r" % it["text"]
        if it.get("fix"):
            line += " -> %r" % it["fix"]
        out.append(line)
    if len(issues) > 50:
        out.append("  ... and %d more" % (len(issues) - 50))
    if fixes:
        out.append("%d issue(s) auto-fixable (use --fix)." % len(fixes))
    return "\n".join(out)
