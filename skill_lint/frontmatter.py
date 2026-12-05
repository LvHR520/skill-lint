"""Parse the tiny YAML subset that SKILL.md frontmatter actually uses.

Why not PyYAML: a linter that cannot run on a bare `python` is a linter nobody
runs. Skill frontmatter is scalars only (`key: value`, quoted or block), so a
60-line parser covers it and still reports the errors that matter.

The interesting failure mode is the one YAML makes invisible: an unquoted colon.
`description: PDF tools: merge, split` is a YAML error, and different loaders
report it at different lines, or silently keep only `PDF tools`.
"""

from __future__ import annotations

import re

KEY_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s*:\s*(.*)$")
BLOCK_MARKS = ("|", ">", "|-", ">-", "|+", ">+")


class Frontmatter:
    def __init__(self, meta=None, body="", body_start=1, errors=None):
        self.meta = meta or {}
        self.body = body
        self.body_start = body_start  # 1-based line number of the first body line
        self.errors = errors or []    # list of (line, message)

    @property
    def present(self):
        return self.meta is not None and self.body_start > 1

    def get(self, key, default=""):
        return self.meta.get(key, default)


def _unquote(value):
    quote = value[0]
    inner = value[1:-1]
    if quote == '"':
        return inner.replace('\\"', '"').replace("\\\\", "\\")
    return inner.replace("''", "'")


def parse(text):
    """Return a Frontmatter. Never raises: syntax problems land in `.errors`."""
    text = text.lstrip("\ufeff")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    if not lines or lines[0].strip() != "---":
        return Frontmatter(
            meta={}, body=text, body_start=1,
            errors=[(1, "line 1 must be '---'; without frontmatter there is no name/description")],
        )

    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() in ("---", "..."):
            end = i
            break
    if end is None:
        return Frontmatter(
            meta={}, body="", body_start=1,
            errors=[(1, "frontmatter opened on line 1 but never closed with '---'")],
        )

    meta = {}
    errors = []
    last_key = None
    block = None

    i = 1
    while i < end:
        raw = lines[i]
        line_no = i + 1
        stripped = raw.strip()

        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        indent = len(raw) - len(raw.lstrip(" "))
        if indent > 0 and last_key is not None:
            if block == "|":
                meta[last_key] += ("\n" if meta[last_key] else "") + stripped
            else:
                meta[last_key] = (meta[last_key] + " " + stripped).strip()
            i += 1
            continue

        match = KEY_RE.match(raw)
        if not match:
            errors.append((line_no, "expected 'key: value', got: %s" % stripped[:60]))
            i += 1
            continue

        key, value = match.group(1), match.group(2).strip()
        block = None

        if key in meta:
            errors.append((line_no, "duplicate key '%s'; the last one silently wins" % key))

        if value in BLOCK_MARKS:
            block = "|" if value.startswith("|") else ">"
            meta[key] = ""
            last_key = key
            i += 1
            continue

        if value[:1] in ("'", '"'):
            if len(value) < 2 or not value.endswith(value[0]):
                errors.append((line_no, "unterminated quote on '%s'" % key))
                meta[key] = value[1:]
            else:
                meta[key] = _unquote(value)
        else:
            if ": " in value:
                errors.append((
                    line_no,
                    "unquoted ': ' in '%s' is invalid YAML; quote the value" % key,
                ))
            if " #" in value:
                value = value.split(" #", 1)[0].rstrip()
            meta[key] = value

        last_key = key
        i += 1

    body = "\n".join(lines[end + 1:])
    return Frontmatter(meta=meta, body=body, body_start=end + 2, errors=errors)