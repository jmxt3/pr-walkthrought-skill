import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS_DIR = os.path.join(ROOT, "skills", "pr-demo-walkthrough", "scripts")
sys.dont_write_bytecode = True
sys.path.insert(0, SCRIPTS_DIR)

import code_beats as cb


class CodeBeatsTests(unittest.TestCase):
    def test_is_mostly_added(self):
        all_added = "@@ -0,0 +1,5 @@\n+export function f() {\n+  return 1;\n+}\n+// done"
        mixed = "@@ -1,3 +1,4 @@\n const a = 1;\n-const b = 2;\n+const b = 3;\n+return a + b;"
        self.assertTrue(cb.is_mostly_added(all_added))
        self.assertFalse(cb.is_mostly_added(mixed))
        self.assertFalse(cb.is_mostly_added("+one line"))

    def test_validate_step_visuals_catches_invalid_inputs(self):
        step = {
            "kind": "diff",
            "diff": "@@ -1,2 +1,3 @@\n a\n+b\n+c",
            "visual": "shots/does-not-exist.png",
            "example": {},
            "beats": [
                {"lines": [3, 1], "at": 1.5},
                {"lines": [1, 10]},
            ],
        }
        probs = cb.validate_step_visuals(step, "step 02")
        self.assertTrue(any("visual image not found" in p for p in probs))
        self.assertTrue(any("example must be an object" in p for p in probs))
        self.assertTrue(any("out of range" in p for p in probs))
        self.assertTrue(any("between 0 and 1" in p for p in probs))

    def test_match_phrase_time_handles_punctuation_and_case(self):
        words = [
            {"w": "We", "s": 0.2, "e": 0.4},
            {"w": "call", "s": 0.4, "e": 0.7},
            {"w": "validateOrder()", "s": 0.7, "e": 1.4},
            {"w": "first,", "s": 1.4, "e": 1.8},
            {"w": "then", "s": 1.9, "e": 2.1},
            {"w": "return", "s": 2.1, "e": 2.5},
            {"w": "400.", "s": 2.5, "e": 3.0},
        ]
        self.assertEqual(cb.match_phrase_time("validateOrder first", words), 0.7)
        self.assertEqual(cb.match_phrase_time("return 400", words), 2.1)
        self.assertIsNone(cb.match_phrase_time("missing phrase", words))

    def test_resolve_beats_phrase_at_even_and_legacy_focus(self):
        words = [
            {"w": "Validate", "s": 0.5, "e": 1.0},
            {"w": "first", "s": 1.0, "e": 1.4},
            {"w": "then", "s": 2.0, "e": 2.3},
            {"w": "save", "s": 2.3, "e": 2.8},
        ]
        step = {
            "beats": [
                {"when": "validate first", "lines": [2, 4], "title": "Validate"},
                {"at": 0.5, "lines": [5, 7], "title": "Branch"},
                {"lines": [10, 12], "title": "Save"},
            ]
        }
        resolved = cb.resolve_beats(step, words, duration=10.0, nlines=24, lead=0.6)
        self.assertEqual(len(resolved), 3)
        self.assertAlmostEqual(resolved[0]["t"], 1.1)
        self.assertEqual(resolved[0]["lines"], [2, 4])
        self.assertEqual(resolved[0]["beat"], 0)
        self.assertAlmostEqual(resolved[1]["t"], 5.0)
        self.assertGreater(resolved[2]["t"], resolved[1]["t"])
        self.assertEqual(resolved[2]["scroll_y"], (10 - 5) * 36)

        legacy = {"focus": [{"line": 0, "at": 0}, {"line": 12, "at": 0.4}]}
        legacy_res = cb.resolve_beats(legacy, [], duration=10.0, nlines=24)
        self.assertIsNone(legacy_res[0]["lines"])
        self.assertIsNone(legacy_res[0]["beat"])
        self.assertEqual(legacy_res[1]["scroll_y"], (12 - 4) * 36)

    def test_companion_html_and_md_escape_and_omit_empty(self):
        import html

        step = {
            "analogy": "Like a <bouncer> at the door.",
            "example": {"label": "Bad input", "in": "{}", "out": "400"},
            "gotcha": "Avoid 500 leaks",
            "beats": [{"title": "Check", "note": "Guard first", "lines": [2, 4]}],
        }
        out_html = cb.companion_html(step, lambda p: p, html.escape, mode="slide")
        self.assertIn("rail--slide", out_html)
        self.assertIn("&lt;bouncer&gt;", out_html)
        self.assertIn('data-beat="0"', out_html)
        self.assertNotIn("rail-sketch", out_html)

        out_md = "\n".join(cb.companion_md(step))
        self.assertIn("> **Analogy.** Like a <bouncer> at the door.", out_md)
        self.assertIn("**Bad input.** In: `{}` -> Out: `400`", out_md)
        self.assertIn("1. **Check** (lines 2-4) - Guard first", out_md)

    def test_cli_help(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(SCRIPTS_DIR, "code_beats.py"), "--help"],
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("walkthrough.json", proc.stdout)

    def test_build_no_video_renders_split_and_new_gutter_and_merge_danger(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest = {
                "title": "Test visual build",
                "pr": "https://github.com/acme/demo/pull/7",
                "type": "feature",
                "summary": {"goal": "G", "before": "B", "after": "A"},
                "mergeDanger": {"door": "two-way", "blastRadius": "orders-api", "note": "Safe rollback."},
                "steps": [
                    {
                        "id": "01",
                        "kind": "diff",
                        "title": "Add helper",
                        "claim": "Pure helper validates payloads.",
                        "filename": "src/v.ts",
                        "language": "ts",
                        "diff": "@@ -0,0 +1,5 @@\n+export function v(x: number) {\n+  if (x <= 0) return false;\n+  return true;\n+}",
                        "analogy": "Like a bouncer checking IDs.",
                        "example": {"label": "Negative", "in": "v(-1)", "out": "false"},
                        "gotcha": "Zero must be rejected too.",
                        "beats": [
                            {"lines": [2, 3], "title": "Guard <= 0", "note": "Reject bad values", "at": 0.1},
                            {"lines": [4, 4], "title": "Accept positive", "at": 0.6},
                        ],
                        "prove": "Unit tests pass.",
                    }
                ],
            }
            mpath = os.path.join(tmp, "walkthrough.json")
            with open(mpath, "w", encoding="utf-8") as f:
                json.dump(manifest, f)
            subprocess.run(
                [sys.executable, os.path.join(SCRIPTS_DIR, "build.py"), mpath, "--no-video", "--no-pdf"],
                check=True,
                capture_output=True,
                text=True,
            )
            with open(os.path.join(tmp, "report.html"), encoding="utf-8") as f:
                html_out = f.read()
            with open(os.path.join(tmp, "report.md"), encoding="utf-8") as f:
                md_out = f.read()
            self.assertIn('class="code-split"', html_out)
            self.assertIn("codebox--new", html_out)
            self.assertIn("rail-analogy", html_out)
            self.assertIn('data-beat="0"', html_out)
            self.assertIn("Door: two-way", html_out)
            self.assertIn("## Merge danger", md_out)
            self.assertIn("> **Analogy.** Like a bouncer checking IDs.", md_out)


if __name__ == "__main__":
    unittest.main()
