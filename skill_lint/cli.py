"""Command line entry point.

Two rules learned the hard way, both visible in the code below:

* stdout gets reconfigured to UTF-8. On Windows a piped child process otherwise
  writes cp936 and every CJK description turns into boxes in the demo GIF.
* a missing skill is not a crash. `check <path>` on a directory with no
  SKILL.md exits 1 with a sentence, because that is a real answer.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from .rules import check_skill, find_skills

BAR = "-" * 74


def _display(path):
    try:
        rel = os.path.relpath(path)
    except ValueError:
        return path
    return rel if not rel.startswith("..") else path


def _print_report(report, quiet=False):
    head = "%-28s %s" % (report.name[:28], _display(report.path))
    print(head)
    for finding in report.findings:
        if quiet and finding.level == "ok":
            continue
        print("  %-5s %-12s %s" % (finding.level.upper() if finding.level == "error" else finding.level,
                                   finding.check, finding.message))
    print("  score %d/100 %s" % (report.score, report.grade))


def cmd_check(args):
    paths = args.paths or ["."]
    files = []
    for path in paths:
        if not os.path.exists(path):
            print("skill-lint: no such path: %s" % path, file=sys.stderr)
            return 2
        found = find_skills(path)
        if not found:
            print("skill-lint: no SKILL.md under %s" % path, file=sys.stderr)
            return 2
        files.extend(found)

    reports = [check_skill(f) for f in files]

    if args.json:
        payload = {
            "tool": "skill-lint",
            "version": __version__,
            "skills": [r.as_dict() for r in reports],
            "summary": {
                "total": len(reports),
                "pass": sum(1 for r in reports if r.verdict == "pass"),
                "warn": sum(1 for r in reports if r.verdict == "warn"),
                "broken": sum(1 for r in reports if r.verdict == "broken"),
            },
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return _exit_code(reports, args.strict)

    print("skill-lint %s  ·  %d skill%s  ·  %s" % (
        __version__, len(reports), "" if len(reports) == 1 else "s",
        ", ".join(_display(os.path.abspath(p)) for p in paths)))
    print(BAR)
    for report in reports:
        _print_report(report, quiet=args.quiet)
        print(BAR)

    broken = [r for r in reports if r.verdict == "broken"]
    warned = [r for r in reports if r.verdict == "warn"]
    passed = [r for r in reports if r.verdict == "pass"]
    tail = "%d pass" % len(passed)
    if warned:
        tail += " / %d warn" % len(warned)
    if broken:
        tail += " / %d broken" % len(broken)
    print(tail)
    return _exit_code(reports, args.strict)


def _exit_code(reports, strict):
    if any(r.verdict == "broken" for r in reports):
        return 1
    if strict and any(r.verdict == "warn" for r in reports):
        return 1
    return 0


def cmd_catalog(args):
    """Print exactly what the model sees before deciding to load a skill."""
    files = []
    for path in args.paths or ["."]:
        found = find_skills(path)
        if not found:
            print("skill-lint: no SKILL.md under %s" % path, file=sys.stderr)
            return 2
        files.extend(found)
    for path in files:
        report = check_skill(path)
        desc = " ".join(str(report.meta.get("description", "")).split())
        if len(desc) > 180:
            desc = desc[:177] + "..."
        print("%s — %s" % (report.name, desc))
        if not desc:
            print("  (no description: this skill is invisible)")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="skill-lint",
        description="Lint SKILL.md files: the catalog only shows name and description.",
    )
    parser.add_argument("--version", action="version", version="skill-lint " + __version__)
    subs = parser.add_subparsers(dest="command")

    check = subs.add_parser("check", help="check one or more skills (default)")
    check.add_argument("paths", nargs="*", help="skill dir, SKILL.md, or a tree containing skills")
    check.add_argument("--json", action="store_true", help="machine-readable output")
    check.add_argument("--quiet", action="store_true", help="hide ok lines")
    check.add_argument("--strict", action="store_true", help="warnings also exit 1 (use in CI)")
    check.set_defaults(func=cmd_check)

    catalog = subs.add_parser("catalog", help="show what the model sees (name + description)")
    catalog.add_argument("paths", nargs="*")
    catalog.set_defaults(func=cmd_catalog)
    return parser


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass

    parser = build_parser()
    args = parser.parse_args(argv)

    # `skill-lint some/dir` should work as well as `skill-lint check some/dir`
    if args.command is None:
        args = parser.parse_args(["check"] + (argv if argv is not None else sys.argv[1:]))

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())