#!/usr/bin/env python3
"""Tests for _shared/scripts/adr.py."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parent / "adr.py"
_spec = importlib.util.spec_from_file_location("adr", _SCRIPT)
assert _spec and _spec.loader
adr = importlib.util.module_from_spec(_spec)
sys.modules["adr"] = adr
_spec.loader.exec_module(adr)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def adr_text(title: str, body: str = "We decided X because Y.",
             applies: list[str] | None = None, extra: str = "") -> str:
    applies = ["src/**"] if applies is None else applies
    front = "---\napplies-to:\n" + "".join(f'  - "{g}"\n' for g in applies) + extra + "---\n\n"
    return f"{front}# {title}\n\n{body}\n"


def run(argv: list[str], stdin: str | None = None) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    old_stdin = sys.stdin
    if stdin is not None:
        sys.stdin = io.StringIO(stdin)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = adr.main(argv)
    finally:
        sys.stdin = old_stdin
    return code, out.getvalue(), err.getvalue()


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def init_git(root: Path) -> None:
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "config", "commit.gpgsign", "false")


class TempRepo(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.adr_dir = self.root / "docs" / "adr"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def cli(self, *argv: str, stdin: str | None = None) -> tuple[int, str, str]:
        return run(["--root", str(self.root), *argv], stdin=stdin)


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------


class TestGlobMatching(unittest.TestCase):
    def check(self, pattern: str, path: str, expected: bool) -> None:
        self.assertEqual(bool(adr.glob_to_regex(pattern).match(path)), expected,
                         f"{pattern!r} vs {path!r}")

    def test_double_star_spans_directories(self) -> None:
        self.check("internal/**", "internal/a/b.go", True)
        self.check("**/*.go", "a.go", True)
        self.check("**/*.go", "x/y/a.go", True)
        self.check("src/**/test_*.py", "src/test_x.py", True)

    def test_single_star_stays_in_segment(self) -> None:
        self.check("internal/*.go", "internal/a.go", True)
        self.check("internal/*.go", "internal/x/a.go", False)

    def test_directory_pattern_matches_children_only(self) -> None:
        self.check("internal/api", "internal/api/x.go", True)
        self.check("internal/api/", "internal/api/x.go", True)
        self.check("internal/api", "internal/apix/x.go", False)

    def test_glob_reaches_under_a_directory(self) -> None:
        reach = adr.glob_reaches_under
        self.assertTrue(reach("internal/agent/os/**", "internal/agent/os"))
        self.assertTrue(reach("internal/agent/os/**", "internal/agent"))
        self.assertTrue(reach("internal/agent/os/*.go", "internal/agent/"))
        self.assertTrue(reach("**/delta/*.go", "internal"))
        self.assertTrue(reach("internal/*/os/**", "internal/agent"))
        self.assertTrue(reach("internal/agent/**", "internal/agent/os"))
        self.assertTrue(reach("internal/**", "."))
        self.assertFalse(reach("internal/agent/os/**", "internal/api"))
        self.assertFalse(reach("internal/agent/os/**", "internal/agent/osx"))
        self.assertFalse(reach("web/**", "internal"))

    def test_dot_directories_and_leading_dot_slash(self) -> None:
        self.check(".github/**", ".github/workflows/ci.yml", True)
        self.check("./src/**", "src/a.py", True)


class TestFrontmatter(unittest.TestCase):
    def test_block_and_inline_lists_and_quotes(self) -> None:
        fields, errors = adr.parse_frontmatter([
            "applies-to:",
            '  - "src/**"',
            "  - lib/*.py",
            'source: "EDM-1 design DD-2"',
            "supersedes: ['0004', 7]",
        ])
        self.assertEqual(errors, [])
        self.assertEqual(fields["applies-to"], ["src/**", "lib/*.py"])
        self.assertEqual(fields["source"], "EDM-1 design DD-2")
        self.assertEqual(fields["supersedes"], ["0004", "7"])

    def test_unparseable_line_is_an_error(self) -> None:
        _, errors = adr.parse_frontmatter(["just text"])
        self.assertEqual(len(errors), 1)

    def test_list_item_without_key_is_an_error(self) -> None:
        _, errors = adr.parse_frontmatter(["  - orphan"])
        self.assertIn("outside a key", errors[0])


class TestParseAdr(TempRepo):
    def test_full_record(self) -> None:
        path = write(self.root, "0003-x.md", adr_text(
            "Use the queue", body="Body.\n\n## Considered Options\n\n- Outbox.",
            extra='source: "F-1 design DD-1"\nsupersedes: ["0001"]\nstatus: accepted\n'))
        record = adr.parse_adr(path, 3)
        self.assertEqual(record.title, "Use the queue")
        self.assertTrue(record.body.startswith("Body."))
        self.assertEqual(record.applies_to, ["src/**"])
        self.assertEqual(record.source, "F-1 design DD-1")
        self.assertEqual(record.supersedes, [1])
        self.assertEqual(record.unknown_keys, ["status"])
        self.assertEqual(record.errors, [])

    def test_legacy_record_without_frontmatter(self) -> None:
        path = write(self.root, "0001-x.md", "# Legacy\n\nText.\n")
        record = adr.parse_adr(path, 1)
        self.assertFalse(record.has_frontmatter)
        self.assertIsNone(record.applies_to)
        self.assertEqual(record.title, "Legacy")

    def test_unclosed_frontmatter_and_missing_title(self) -> None:
        unclosed = adr.parse_adr(write(self.root, "0001-a.md", "---\napplies-to: x\n"), 1)
        self.assertIn("not closed", unclosed.errors[0])
        untitled = adr.parse_adr(write(self.root, "0002-b.md", "No heading.\n"), 2)
        self.assertIn("missing '# Title'", untitled.errors[0])

    def test_bad_supersedes_and_empty_applies(self) -> None:
        path = write(self.root, "0001-a.md",
                     "---\napplies-to:\nsupersedes: [abc]\n---\n\n# T\n\nB.\n")
        record = adr.parse_adr(path, 1)
        self.assertIn("applies-to is empty", record.errors)
        self.assertTrue(any("not an ADR number" in e for e in record.errors))


class TestSlugify(unittest.TestCase):
    def test_slug(self) -> None:
        self.assertEqual(adr.slugify("Use UUIDv7 for request IDs!"), "use-uuidv7-for-request-ids")
        self.assertEqual(adr.slugify("!!!"), "decision")
        self.assertLessEqual(len(adr.slugify("word " * 40)), adr.SLUG_MAX)

    def test_long_title_cuts_at_word_and_drops_trailing_filler(self) -> None:
        slug = adr.slugify(
            "Decision records live in the code repository and only the adr skill writes them")
        self.assertEqual(slug, "decision-records-live-in-the-code-repository")


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


class TestNextId(TempRepo):
    def test_empty_directory_starts_at_one(self) -> None:
        code, out, _ = self.cli("next-id")
        self.assertEqual((code, out.strip()), (0, "0001"))

    def test_uses_highest_existing_number(self) -> None:
        write(self.root, "docs/adr/0002-a.md", adr_text("A"))
        write(self.root, "docs/adr/0007-b.md", adr_text("B"))
        self.assertEqual(self.cli("next-id")[1].strip(), "0008")

    def test_deleted_numbers_in_git_history_are_not_reused(self) -> None:
        init_git(self.root)
        write(self.root, "docs/adr/0001-a.md", adr_text("A"))
        write(self.root, "docs/adr/0002-b.md", adr_text("B"))
        git(self.root, "add", ".")
        git(self.root, "commit", "-qm", "add")
        (self.adr_dir / "0002-b.md").unlink()
        git(self.root, "commit", "-qam", "delete")
        self.assertEqual(self.cli("next-id")[1].strip(), "0003")


class TestNew(TempRepo):
    def test_creates_record_and_index(self) -> None:
        code, out, err = self.cli(
            "new", "--title", "Revocation uses the work queue",
            "--applies-to", "internal/revocation/**", "--source", "F-1 design DD-1",
            "--body-file", "-", stdin="We publish after commit because the queue retries.\n")
        self.assertEqual(code, 0, err)
        self.assertEqual(out.splitlines()[0], "docs/adr/0001-revocation-uses-the-work-queue.md")
        record = adr.parse_adr(self.adr_dir / "0001-revocation-uses-the-work-queue.md", 1)
        self.assertEqual(record.errors, [])
        self.assertEqual(record.applies_to, ["internal/revocation/**"])
        self.assertEqual(record.source, "F-1 design DD-1")
        readme = (self.adr_dir / "README.md").read_text(encoding="utf-8")
        self.assertIn("# Architecture Decision Records", readme)
        self.assertIn("[0001](0001-revocation-uses-the-work-queue.md)", readme)

    def test_supersede_deletes_old_record(self) -> None:
        write(self.root, "docs/adr/0001-old.md", adr_text("Old"))
        body = self.root / "body.md"
        body.write_text("New reason.\n\n## Considered Options\n\n- Old way: dropped.\n")
        code, out, err = self.cli("new", "--title", "New", "--applies-to", "src/**",
                                  "--supersedes", "1", "--body-file", str(body))
        self.assertEqual(code, 0, err)
        self.assertFalse((self.adr_dir / "0001-old.md").exists())
        self.assertIn("deleted docs/adr/0001-old.md", out)
        record = adr.parse_adr(self.adr_dir / "0002-new.md", 2)
        self.assertEqual(record.supersedes, [1])
        self.assertEqual(self.cli("lint")[0], 0)

    def test_rejects_missing_superseded_record(self) -> None:
        code, _, err = self.cli("new", "--title", "T", "--applies-to", "src/**",
                                "--supersedes", "9", "--body-file", "-", stdin="B.\n")
        self.assertEqual(code, 1)
        self.assertIn("does not exist", err)
        self.assertFalse(self.adr_dir.exists())

    def test_rejects_body_with_title_heading_or_empty_body(self) -> None:
        code, _, err = self.cli("new", "--title", "T", "--applies-to", "src/**",
                                "--body-file", "-", stdin="# T\n\nB.\n")
        self.assertEqual(code, 1)
        self.assertIn("must not repeat", err)
        code, _, _ = self.cli("new", "--title", "T", "--applies-to", "src/**",
                              "--body-file", "-", stdin="  \n")
        self.assertEqual(code, 1)


class TestIndex(TempRepo):
    def test_write_preserves_text_outside_block(self) -> None:
        write(self.root, "docs/adr/0001-a.md", adr_text("A | B"))
        write(self.root, "docs/adr/README.md", "# Our decisions\n\nHand-written intro.\n")
        self.assertEqual(self.cli("index", "--write")[0], 0)
        readme = (self.adr_dir / "README.md").read_text(encoding="utf-8")
        self.assertTrue(readme.startswith("# Our decisions\n\nHand-written intro.\n"))
        self.assertIn("A \\| B", readme)
        write(self.root, "docs/adr/README.md", readme + "\nFooter text.\n")
        write(self.root, "docs/adr/0002-b.md", adr_text("B"))
        self.assertEqual(self.cli("index", "--check")[0], 1)
        self.assertEqual(self.cli("index", "--write")[0], 0)
        readme = (self.adr_dir / "README.md").read_text(encoding="utf-8")
        self.assertIn("Footer text.", readme)
        self.assertEqual(readme.count(adr.INDEX_START), 1)
        self.assertEqual(self.cli("index", "--check")[0], 0)

    def test_legacy_records_show_as_unscoped(self) -> None:
        write(self.root, "docs/adr/0001-a.md", "# Legacy\n\nText.\n")
        _, out, _ = self.cli("index")
        self.assertIn("(unscoped)", out)

    def test_write_requires_directory(self) -> None:
        self.assertEqual(self.cli("index", "--write")[0], 1)


class TestLint(TempRepo):
    def lint(self) -> tuple[int, str]:
        code, out, _ = self.cli("lint")
        return code, out

    def test_no_directory_is_clean(self) -> None:
        self.assertEqual(self.lint(), (0, "adr lint: 0 error(s), 0 warning(s)\n"))

    def test_clean_repository(self) -> None:
        write(self.root, "src/app.py", "x = 1\n")
        write(self.root, "docs/adr/0001-a.md", adr_text("A"))
        self.cli("index", "--write")
        code, out = self.lint()
        self.assertEqual(code, 0, out)
        self.assertIn("0 error(s), 0 warning(s)", out)

    def test_errors(self) -> None:
        write(self.root, "src/app.py", "x = 1\n")
        write(self.root, "docs/adr/0001-a.md", adr_text("A"))
        write(self.root, "docs/adr/0001-b.md", adr_text("B"))
        write(self.root, "docs/adr/0002-c.md", adr_text("C", extra='supersedes: ["0001"]\n'))
        code, out = self.lint()
        self.assertEqual(code, 1)
        self.assertIn("duplicate ADR number", out)
        self.assertIn("supersedes 0001, which still exists", out)
        self.assertIn("index block is missing or stale", out)

    def test_warnings(self) -> None:
        write(self.root, "src/app.py", "x = 1\n")
        write(self.root, "docs/adr/0001-legacy.md", "# Legacy\n\nText.\n")
        write(self.root, "docs/adr/0002-dead.md", adr_text("Dead", applies=["gone/**"]))
        write(self.root, "docs/adr/0003-status.md", adr_text("S", extra="status: proposed\n"))
        write(self.root, "docs/adr/0004-long.md", adr_text("Long", body="word " * 300))
        write(self.root, "docs/adr/0005-Bad_Slug.md", adr_text("Slug"))
        write(self.root, "docs/adr/notes.md", "# Notes\n")
        self.cli("index", "--write")
        code, out = self.lint()
        self.assertEqual(code, 0, out)
        self.assertIn("0001-legacy.md: no applies-to", out)
        self.assertIn("`gone/**` matches no files", out)
        self.assertIn("unused frontmatter key(s) status", out)
        self.assertIn("body is 300 words", out)
        self.assertIn("slug should be lowercase kebab-case", out)
        self.assertIn("notes.md: not named NNNN-slug.md", out)

    def test_cross_cutting_glob_is_never_dead(self) -> None:
        write(self.root, "docs/adr/0001-a.md", adr_text("A", applies=["**"]))
        self.cli("index", "--write")
        code, out = self.lint()
        self.assertEqual(code, 0)
        self.assertNotIn("matches no files", out)


class TestApplies(TempRepo):
    def setUp(self) -> None:
        super().setUp()
        write(self.root, "docs/adr/0001-queue.md", adr_text(
            "Queue", body="Use the queue.", applies=["internal/queue/**"],
            extra='source: "EDM-10 design DD-1"\n'))
        write(self.root, "docs/adr/0002-auth.md", adr_text("Auth", applies=["**"]))
        write(self.root, "docs/adr/0003-ui.md", adr_text("UI", applies=["web/**"]))
        write(self.root, "docs/adr/0004-legacy.md", "# Legacy choice\n\nText.\n")

    def test_no_directory(self) -> None:
        empty = tempfile.TemporaryDirectory()
        self.addCleanup(empty.cleanup)
        code, out, _ = run(["--root", empty.name, "applies", "--paths", "a.py"])
        self.assertEqual((code, out.strip()), (0, "No decision records directory (docs/adr/)."))

    def test_path_cross_cutting_and_unscoped(self) -> None:
        code, out, _ = self.cli("applies", "--paths", "./internal/queue/worker.go")
        self.assertEqual(code, 0)
        self.assertLess(out.index("ADR-0001: Queue"), out.index("ADR-0002: Auth"))
        self.assertIn("path `internal/queue/worker.go` via `internal/queue/**`", out)
        self.assertIn("cross-cutting", out)
        self.assertIn("Use the queue.", out)
        self.assertNotIn("ADR-0003", out)
        self.assertIn("Unscoped ADRs", out)
        self.assertIn("ADR-0004 Legacy choice", out)

    def test_directory_paths_load_adrs_scoped_beneath_them(self) -> None:
        write(self.root, "internal/queue/worker.go", "package queue\n")
        for directory in ("internal/queue", "internal", "internal/"):
            _, out, _ = self.cli("applies", "--paths", directory)
            self.assertIn("ADR-0001: Queue", out, directory)
            self.assertNotIn("ADR-0003", out, directory)
        _, out, _ = self.cli("applies", "--paths", "internal")
        self.assertIn("`internal/queue/**` under `internal`", out)

    def test_file_paths_do_not_reach_beneath_themselves(self) -> None:
        write(self.root, "docs/adr/0005-go.md", adr_text("Go", applies=["**/*.go"]))
        write(self.root, "Makefile", "all:\n")
        _, out, _ = self.cli("applies", "--paths", "Makefile", "internal")
        self.assertNotIn("ADR-0005", out)
        _, out, _ = self.cli("applies", "--paths", "internal/")
        self.assertIn("ADR-0005: Go", out)

    def test_body_headings_nest_under_the_adr_heading(self) -> None:
        write(self.root, "docs/adr/0005-opts.md", adr_text(
            "Opts", body="Why.\n\n## Considered Options\n\n- Other.", applies=["lib/**"]))
        _, out, _ = self.cli("applies", "--paths", "lib/a.py")
        self.assertIn("\n### Considered Options\n", out)
        self.assertNotIn("\n## Considered Options\n", out)

    def test_source_match_and_paths_file(self) -> None:
        code, out, _ = self.cli("applies", "--source", "edm-10", "--paths-file", "-",
                                stdin="web/app.tsx\n\n")
        self.assertEqual(code, 0)
        self.assertIn('source "EDM-10 design DD-1"', out)
        self.assertIn("ADR-0003: UI", out)

    def test_limit_lists_the_rest_by_title(self) -> None:
        _, out, _ = self.cli("applies", "--paths", "internal/queue/a.go", "web/a.tsx",
                             "--limit", "1")
        self.assertIn("ADR-0001: Queue", out)
        self.assertIn("Also applies (not shown):", out)
        self.assertIn("ADR-0003 UI", out)

    def test_no_match_message(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        write(Path(tmp.name), "docs/adr/0001-ui.md", adr_text("UI", applies=["web/**"]))
        _, out, _ = run(["--root", tmp.name, "applies", "--paths", "lib/a.py"])
        self.assertEqual(out.strip(), "No decision records apply to these paths.")

    def test_json(self) -> None:
        _, out, _ = self.cli("applies", "--paths", "web/a.tsx", "--json")
        data = json.loads(out)
        self.assertTrue(data["adr_dir_exists"])
        self.assertEqual([m["id"] for m in data["matched"]], ["0003", "0002"])
        self.assertEqual([u["id"] for u in data["unscoped"]], ["0004"])


class TestRules(TempRepo):
    """--rules prints contract sections so callers never load the whole file."""

    def test_reading_rules_precede_the_digest(self) -> None:
        write(self.root, "docs/adr/0001-queue.md", adr_text("Queue", applies=["src/**"]))
        code, out, _ = self.cli("applies", "--rules", "reading", "--paths", "src/a.py")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("# Rules for decision records\n"))
        self.assertIn("**Flag conflicts explicitly.**", out)
        self.assertLess(out.index("Design fallback"), out.index("# Decision records that apply"))
        self.assertNotIn("rules:reading", out)
        self.assertNotIn("Conformance Review", out)

    def test_reading_rules_are_skipped_when_no_adr_is_listed(self) -> None:
        _, out, _ = self.cli("applies", "--rules", "reading", "--paths", "src/a.py")
        self.assertEqual(out.strip(), "No decision records directory (docs/adr/).")
        write(self.root, "docs/adr/0001-ui.md", adr_text("UI", applies=["web/**"]))
        _, out, _ = self.cli("applies", "--rules", "reading", "--paths", "src/a.py")
        self.assertEqual(out.strip(), "No decision records apply to these paths.")

    def test_conformance_rules_include_the_four_tests_and_always_print(self) -> None:
        code, out, _ = self.cli("applies", "--rules", "conformance", "--paths", "src/a.py")
        self.assertEqual(code, 0)
        self.assertIn("## Conformance Review", out)
        self.assertIn("**Undocumented decision.**", out)
        self.assertIn("## When to Record One", out)
        self.assertIn("4. **Binds beyond the change that made it.**", out)
        self.assertNotIn("](#", out, "in-page links are flattened to text")
        self.assertTrue(out.rstrip().endswith("No decision records directory (docs/adr/)."))

    def test_json_carries_rules(self) -> None:
        _, out, _ = self.cli("applies", "--rules", "conformance", "--json")
        self.assertIn("**Deviation.**", json.loads(out)["rules"])
        _, out, _ = self.cli("applies", "--json")
        self.assertNotIn("rules", json.loads(out))

    def test_missing_block_fails(self) -> None:
        contract = write(self.root, "contract.md", "# Contract\n\nNo markers.\n")
        with self.assertRaises(ValueError):
            adr.render_rules("reading", contract)

    def test_real_contract_has_every_block(self) -> None:
        for kind in adr.RULE_SETS:
            self.assertTrue(adr.render_rules(kind).startswith("# Rules for decision records"))


class TestParser(unittest.TestCase):
    def test_command_required(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                adr.build_parser().parse_args([])
        self.assertEqual(ctx.exception.code, 2)

    def test_index_modes_are_exclusive(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                adr.build_parser().parse_args(["index", "--write", "--check"])


if __name__ == "__main__":
    unittest.main()
