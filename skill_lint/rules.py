"""The checks. One finding per check, so the report stays readable at 24 lines.

Each finding is `ok`, `warn` or `error`:

* error — the skill is broken: it cannot be loaded, or it is invisible.
* warn  — it loads, but it will underperform (or cost context).
* ok    — one line of evidence, not a celebration.
"""

from __future__ import annotations

import os
import re

from .frontmatter import parse

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_NAME = 64
MAX_DESC = 1024
SHORT_DESC = 40
MAX_BODY_LINES = 500

KNOWN_KEYS = {
    "name", "description", "license", "allowed-tools", "compatibility",
    "metadata", "version", "author", "homepage",
}

# "when to use" language. Strong cues name a moment or a request; weak cues
# only name a purpose, which is what a feature list also does.
# Patterns, not substrings: Chinese marks the conditional with 时/用户问, and
# "Use when ..." is the English equivalent. The catalog needs one of these.
STRONG_RE = re.compile(
    r"use when|use this|use it when|whenever|when the user|when you|when an? "
    r"|if the user|trigger"
    r"|当用户|用户说|用户问|用户要|用户想|如果需要|当出现|当你|遇到|触发"
    r"|时(?:使用|用|先|才|再|加载|启动)"
    r"|\bwhen\b",
    re.I,
)
WEAK_RE = re.compile(r"用于|用来|适用于|\bfor \b|helps|帮助|可以|support", re.I)

BOUNDARY_RE = re.compile(
    r"not for|do not use|don't use|does not|do not run|不要用于|不适用于|别用|不用于|不要用来",
    re.I,
)

CONCRETE_CUES = (
    "`", ".md", ".py", ".json", ".yaml", ".yml", ".sh", ".ps1", ".csv",
    "cli", "command", "script", "file", "config",
    "命令", "脚本", "文件", "配置", "目录",
)

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
# Only backticked values that look like a path. `CHANGELOG.md` usually names a
# file the skill writes, not a file it reads, and flagging it is a false alarm.
PATHISH_RE = re.compile(r"`([^`\s]*[/\\][^`\s]*\.(?:md|py|ps1|sh|json|yaml|yml|txt))`")
TEXT_EXT = (".md", ".txt", ".py", ".ps1", ".sh", ".json", ".yaml", ".yml", ".csv")


class Finding:
    def __init__(self, level, check, message):
        self.level = level
        self.check = check
        self.message = message

    def as_dict(self):
        return {"level": self.level, "check": self.check, "message": self.message}


class Report:
    def __init__(self, path, name="", findings=None, score=0, grade="D", meta=None, body=""):
        self.path = path
        self.name = name
        self.findings = findings or []
        self.score = score
        self.grade = grade
        self.meta = meta or {}
        self.body = body

    @property
    def errors(self):
        return [f for f in self.findings if f.level == "error"]

    @property
    def warns(self):
        return [f for f in self.findings if f.level == "warn"]

    @property
    def verdict(self):
        if self.errors:
            return "broken"
        if self.warns:
            return "warn"
        return "pass"

    def as_dict(self):
        return {
            "path": self.path,
            "name": self.name,
            "verdict": self.verdict,
            "score": self.score,
            "grade": self.grade,
            "findings": [f.as_dict() for f in self.findings],
        }


def _short(value, limit=48):
    value = " ".join(str(value).split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _cue(text, pattern):
    match = pattern.search(text or "")
    return match.start() if match else -1


def _snippet(text, start, width=44):
    """Show the words from the cue onward, so the report points at evidence."""
    if start < 0:
        return ""
    piece = " ".join(text[start:].split())
    return piece if len(piece) <= width else piece[: width - 1] + "…"


def score_description(desc):
    """0-100. Every point maps to something a reader can check."""
    desc = desc or ""
    parts = []
    if _cue(desc, STRONG_RE) >= 0:
        parts.append(("trigger", 30))
    if SHORT_DESC <= len(desc) <= MAX_DESC:
        parts.append(("length", 20))
    if any(c in desc.lower() for c in CONCRETE_CUES):
        parts.append(("concrete", 15))
    if len(desc) <= 400:
        parts.append(("compact", 15))
    if _cue(desc, BOUNDARY_RE) >= 0:
        parts.append(("boundary", 10))
    if 0 < len(desc) <= MAX_DESC:
        parts.append(("present", 10))
    return sum(p[1] for p in parts), parts


def _grade(score):
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 50:
        return "C"
    return "D"


def check_skill(path):
    path = os.path.abspath(path)
    skill_dir = os.path.dirname(path)
    dir_name = os.path.basename(skill_dir)
    findings = []

    try:
        with open(path, "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        return Report(path, findings=[Finding("error", "file", "cannot read: %s" % exc)])

    fm = parse(text)
    meta = fm.meta or {}

    # 1. frontmatter
    if fm.errors:
        line, msg = fm.errors[0]
        extra = "" if len(fm.errors) == 1 else " (+%d more)" % (len(fm.errors) - 1)
        findings.append(Finding("error", "frontmatter", "line %d: %s%s" % (line, msg, extra)))
    elif not fm.present:
        findings.append(Finding("error", "frontmatter", "no frontmatter block"))
    else:
        findings.append(Finding("ok", "frontmatter", "%d fields, closed at line %d" % (len(meta), fm.body_start - 2)))

    unknown = [k for k in meta if k not in KNOWN_KEYS]
    if unknown:
        findings.append(Finding(
            "warn", "keys",
            "unknown key(s): %s — a typo here is silently ignored" % ", ".join(unknown[:3]),
        ))

    # 2. name
    name = str(meta.get("name", "")).strip()
    if not name:
        findings.append(Finding("error", "name", "missing: the skill cannot be addressed as /<name>"))
    elif not NAME_RE.match(name):
        findings.append(Finding("error", "name", "'%s' must be lowercase letters/digits/hyphens" % _short(name, 30)))
    elif len(name) > MAX_NAME:
        findings.append(Finding("error", "name", "%d chars, limit is %d" % (len(name), MAX_NAME)))
    elif name != dir_name:
        findings.append(Finding(
            "error", "name",
            "name '%s' but directory is '%s' — one of the two is wrong" % (name, dir_name),
        ))
    else:
        findings.append(Finding("ok", "name", "matches directory (%d chars)" % len(name)))

    # 3. description
    desc = str(meta.get("description", "")).strip()
    if not desc:
        findings.append(Finding(
            "error", "description",
            "missing: the catalog only shows name + description, so nothing can select this skill",
        ))
    elif len(desc) > MAX_DESC:
        findings.append(Finding(
            "error", "description",
            "%d chars, limit is %d — the catalog truncates it, possibly mid-trigger" % (len(desc), MAX_DESC),
        ))
    elif len(desc) < SHORT_DESC:
        findings.append(Finding(
            "warn", "description",
            "only %d chars — too vague to match a real request" % len(desc),
        ))
    else:
        findings.append(Finding("ok", "description", "%d chars, limit %d" % (len(desc), MAX_DESC)))

    # 4. trigger language: the pitch of this tool
    if desc:
        strong = _cue(desc, STRONG_RE)
        weak = _cue(desc, WEAK_RE)
        if strong >= 0:
            findings.append(Finding("ok", "trigger", "when: \"%s\"" % _snippet(desc, strong)))
        elif weak >= 0:
            findings.append(Finding(
                "warn", "trigger",
                "reads like a feature list (\"%s\"); add \"Use when the user ...\"" % _snippet(desc, weak, 24),
            ))
        else:
            findings.append(Finding(
                "warn", "trigger",
                "no when-to-use language — the model cannot tell when to load it",
            ))

    # 5. relative links in the body must exist
    body = fm.body
    refs = []
    for match in LINK_RE.finditer(body):
        refs.append(match.group(1))
    for match in PATHISH_RE.finditer(body):
        refs.append(match.group(1))
    missing = []
    seen = set()
    for ref in refs:
        ref = ref.split("#", 1)[0]
        if not ref or ref in seen:
            continue
        if ref.startswith(("http://", "https://", "mailto:", "/")):
            continue
        if not ref.lower().endswith(TEXT_EXT):
            continue
        seen.add(ref)
        if not os.path.exists(os.path.join(skill_dir, ref)):
            missing.append(ref)
    if missing:
        findings.append(Finding(
            "warn", "links",
            "broken reference(s): %s" % ", ".join(missing[:3]),
        ))
    elif seen:
        findings.append(Finding("ok", "links", "%d relative reference(s), all exist" % len(seen)))

    # 6. body size: everything here is paid for on every load
    body_lines = len([ln for ln in body.split("\n") if ln.strip()])
    if not body_lines:
        findings.append(Finding("warn", "body", "empty body — loading it changes nothing"))
    elif body_lines > MAX_BODY_LINES:
        findings.append(Finding(
            "warn", "body",
            "%d lines of body; move detail into references/ and keep the steps" % body_lines,
        ))
    else:
        findings.append(Finding("ok", "body", "%d lines" % body_lines))

    score, _ = score_description(desc)
    return Report(path=path, name=name or dir_name, findings=findings,
                  score=score, grade=_grade(score), meta=meta, body=body)


def find_skills(root):
    """A SKILL.md file, a skill directory, or a tree that contains skills."""
    root = os.path.abspath(root)
    if os.path.isfile(root):
        return [root] if os.path.basename(root) == "SKILL.md" else []
    direct = os.path.join(root, "SKILL.md")
    if os.path.isfile(direct):
        return [direct]
    found = []
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__", ".venv")]
        if "SKILL.md" in files:
            found.append(os.path.join(base, "SKILL.md"))
    return sorted(found)