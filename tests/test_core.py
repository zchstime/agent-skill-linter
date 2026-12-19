import tempfile, unittest
from pathlib import Path
from agent_skill_linter.__main__ import lint

class Tests(unittest.TestCase):
    def test_good_skill(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"SKILL.md"; p.write_text("---\ndescription: Use when checking docs\n---\n# Docs checker\nTrigger: docs tasks")
            self.assertFalse([x for x in lint(p) if x["severity"]=="error"])
    def test_duplicate_frontmatter_key(self):
        findings = lint(Path(__file__).parent / "fixtures" / "duplicate.md")
        self.assertEqual([item["rule"] for item in findings], ["duplicate-key"])
        self.assertEqual(findings[0]["severity"], "error")
        self.assertIn("description", findings[0]["message"])
        self.assertIn("line 2", findings[0]["message"])
        self.assertIn("line 4", findings[0]["message"])

    def test_nested_keys_and_body_examples_are_not_duplicates(self):
        self.assertEqual(lint(Path(__file__).parent / "fixtures" / "unique.md"), [])

    def test_repeated_keys_keep_the_first_location(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "SKILL.md"
            path.write_text("---\nname: one\nname: two\n'name': three\n...\nname: example")
            repeats = [item["message"] for item in lint(path) if item["rule"] == "duplicate-key"]
            self.assertEqual(repeats, ["name on line 3 repeats line 2.", "name on line 4 repeats line 2."])

    def test_dangerous_and_incomplete(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"SKILL.md"; p.write_text("rm -rf output")
            rules={x["rule"] for x in lint(p)}
            self.assertTrue({"missing-title","missing-description","unsafe-delete"} <= rules)

if __name__ == "__main__": unittest.main()
