"""Tests are the only proof that a linter lints the right things.

Each case below is a mistake someone actually made in a SKILL.md, not a
synthetic edge case: the unquoted colon, the feature list, the missing
description, the name that disagrees with its directory.
"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skill_lint import frontmatter, rules  # noqa: E402


def make_skill(root, name, frontmatter_text, body="# Body\n\nDo the thing.\n"):
    folder = os.path.join(root, name)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "SKILL.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(frontmatter_text + "\n" + body)
    return path


GOOD = """---
name: {name}
description: Turn commits into a changelog section. Use when the user asks for release notes, not for publishing a release.
---"""


class FrontmatterTests(unittest.TestCase):
    def test_quoted_value_keeps_colon(self):
        fm = frontmatter.parse('---\nname: x\ndescription: "a: b"\n---\nbody')
        self.assertEqual(fm.get("description"), "a: b")
        self.assertEqual(fm.errors, [])

    def test_unquoted_colon_is_an_error(self):
        fm = frontmatter.parse("---\ndescription: PDF tools: merge\n---\nbody")
        self.assertEqual(len(fm.errors), 1)
        self.assertIn("invalid YAML", fm.errors[0][1])

    def test_unclosed_frontmatter(self):
        fm = frontmatter.parse("---\nname: x\n")
        self.assertFalse(fm.present)
        self.assertIn("never closed", fm.errors[0][1])

    def test_duplicate_key(self):
        fm = frontmatter.parse("---\nname: a\nname: b\n---\n")
        self.assertTrue(any("duplicate" in e[1] for e in fm.errors))

    def test_block_scalar(self):
        fm = frontmatter.parse("---\ndescription: |\n  one\n  two\n---\n")
        self.assertEqual(fm.get("description"), "one\ntwo")

    def test_plain_continuation(self):
        fm = frontmatter.parse("---\ndescription: one\n  two\n---\n")
        self.assertEqual(fm.get("description"), "one two")

    def test_body_start_line(self):
        fm = frontmatter.parse("---\nname: x\n---\n# hi\n")
        self.assertEqual(fm.body_start, 4)
        self.assertIn("# hi", fm.body)


class RuleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def report(self, name, text, body="# Body\n\nRun it.\n"):
        return rules.check_skill(make_skill(self.root, name, text, body))

    def levels(self, report):
        return {f.check: f.level for f in report.findings}

    def test_good_skill_passes(self):
        report = self.report("changelog", GOOD.format(name="changelog"))
        self.assertEqual(report.verdict, "pass")
        self.assertGreaterEqual(report.score, 85)
        self.assertEqual(report.grade, "A")

    def test_feature_list_is_flagged(self):
        report = self.report("pdf-kit", "---\nname: pdf-kit\ndescription: PDF tools: merge files.\n---")
        # the colon is a parse error too, but the trigger warning must still fire
        self.assertEqual(self.levels(report)["trigger"], "warn")

    def test_chinese_trigger_is_recognised(self):
        report = self.report(
            "survey",
            "---\nname: survey\ndescription: 按三层找现成的：工作区已有、本机已装、网上现成；要做新工具或新方案时先加载。\n---",
        )
        self.assertEqual(self.levels(report)["trigger"], "ok")

    def test_missing_description_is_an_error(self):
        report = self.report("silent", "---\nname: silent\n---")
        self.assertEqual(self.levels(report)["description"], "error")
        self.assertEqual(report.verdict, "broken")

    def test_name_must_match_directory(self):
        report = self.report("real-name", "---\nname: other-name\ndescription: x\n---")
        self.assertEqual(self.levels(report)["name"], "error")

    def test_description_over_limit(self):
        long_desc = "Use when " + ("x" * 1100)
        report = self.report("long", "---\nname: long\ndescription: %s\n---" % long_desc)
        self.assertEqual(self.levels(report)["description"], "error")

    def test_unknown_key_warns(self):
        report = self.report("typo", "---\nname: typo\ndescription: Use when asked.\nallowed_tools: Bash\n---")
        self.assertEqual(self.levels(report)["keys"], "warn")

    def test_broken_relative_link_warns(self):
        report = self.report(
            "links",
            "---\nname: links\ndescription: Use when asked.\n---",
            body="# Body\n\nSee [format](references/format.md).\n",
        )
        self.assertEqual(self.levels(report)["links"], "warn")

    def test_existing_relative_link_is_ok(self):
        folder = os.path.join(self.root, "links2", "references")
        os.makedirs(folder)
        with open(os.path.join(folder, "format.md"), "w", encoding="utf-8") as fh:
            fh.write("# format\n")
        report = self.report(
            "links2",
            "---\nname: links2\ndescription: Use when asked.\n---",
            body="# Body\n\nSee [format](references/format.md).\n",
        )
        self.assertEqual(self.levels(report)["links"], "ok")

    def test_backticked_filename_without_path_is_not_a_link(self):
        report = self.report(
            "writer",
            "---\nname: writer\ndescription: Use when asked.\n---",
            body="# Body\n\nIt prints a `CHANGELOG.md` section.\n",
        )
        self.assertNotIn("links", self.levels(report))


class DiscoveryTests(unittest.TestCase):
    def test_finds_nested_skills_but_skips_node_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_skill(tmp, "one", "---\nname: one\ndescription: Use when asked.\n---")
            nested = os.path.join(tmp, "vendor", "pkg")
            os.makedirs(nested)
            make_skill(nested, "two", "---\nname: two\ndescription: Use when asked.\n---")
            hidden = os.path.join(tmp, "node_modules", "x")
            os.makedirs(hidden)
            make_skill(hidden, "three", "---\nname: three\ndescription: Use when asked.\n---")

            found = [os.path.basename(os.path.dirname(p)) for p in rules.find_skills(tmp)]
            self.assertEqual(found, ["one", "two"])


class EndToEndTests(unittest.TestCase):
    def test_examples_reproduce_the_documented_result(self):
        repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        reports = {
            r.name: r
            for r in (rules.check_skill(p) for p in rules.find_skills(os.path.join(repo, "examples")))
        }
        self.assertEqual(reports["pdf-kit"].verdict, "broken")
        self.assertEqual(reports["changelog-draft"].verdict, "pass")


if __name__ == "__main__":
    unittest.main(verbosity=2)