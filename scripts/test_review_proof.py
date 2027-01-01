"""Offline tests for scripts/review_proof.py.

Run with python3 -m pytest -q scripts/test_review_proof.py (or python3 -m unittest scripts/test_review_proof.py).
Each test builds a throwaway git repository with a main branch and a PR branch.
"""

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("review_proof", os.path.join(HERE, "review_proof.py"))
rp = importlib.util.module_from_spec(spec)
sys.modules["review_proof"] = rp
spec.loader.exec_module(rp)

BRANCH = "agent/fix-search"
PROOF = "reviews/2027-01-01-agent-fix-search.md"


class Repo:
    def __init__(self, path: str):
        self.path = path
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")
        # No background git work that could still be writing when the test removes the directory.
        for key in ("gc.auto=0", "maintenance.auto=false", "core.fsmonitor=false"):
            self.git("config", *key.split("=", 1))
        self.write("README.md", "hello\n")
        self.write("api/app.py", "print('v1')\n")
        self.write("reviews/README.md", "# Reviews\n")
        self.base = self.commit("base")
        self.git("checkout", "-q", "-b", BRANCH)

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", self.path, *args], check=True, capture_output=True, text=True).stdout.strip()

    def write(self, rel: str, text: str) -> None:
        full = os.path.join(self.path, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    def commit(self, msg: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", msg)
        return self.git("rev-parse", "HEAD")

    def proof(self, path: str = PROOF, **fields: str) -> None:
        body = "".join(f"{k}: {v}\n" for k, v in fields.items())
        self.write(path, f"---\n{body}---\nNo findings.\n")

    def check(self, branch: str = BRANCH) -> "rp.Result":
        return rp.check(self.path, self.base, self.git("rev-parse", "HEAD"), branch)


class ReviewProofTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.repo = Repo(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def code_change(self) -> str:
        self.repo.write("api/app.py", "print('v2')\n")
        return self.repo.commit("code")

    def assertFails(self, result, *needles):
        self.assertFalse(result.ok, result.messages)
        text = "\n".join(result.messages)
        for needle in needles:
            self.assertIn(needle, text)

    # Passing cases

    def test_code_review_passes(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "Claude Opus 5.5, Claude Code, high",
                           "kind": "code            # or docs-only", "verdict": "pass"})
        self.repo.commit("proof")
        result = self.repo.check()
        self.assertTrue(result.ok, result.messages)
        self.assertEqual(result.proof, PROOF)
        self.assertEqual(result.kind, "code")

    def test_docs_only_passes(self):
        self.repo.write("docs/guide.md", "new\n")
        self.repo.write(".cursor/rules/x.mdc", "rule\n")
        self.repo.write("notes.txt", "note\n")
        self.repo.proof(kind="docs-only")
        self.repo.commit("docs")
        self.assertTrue(self.repo.check().ok)

    def test_later_proof_edits_still_pass(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.write(PROOF, self.repo.git("show", f"HEAD:{PROOF}") + "\nFixed a typo.\n")
        self.repo.commit("proof edit")
        self.assertTrue(self.repo.check().ok)

    def test_merge_from_main_after_review_passes(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.git("checkout", "-q", "main")
        self.repo.write("billing/other.py", "x = 1\n")
        new_base = self.repo.commit("someone else's PR")
        self.repo.git("checkout", "-q", BRANCH)
        self.repo.git("merge", "-q", "--no-edit", "main")
        self.repo.base = new_base
        self.assertTrue(self.repo.check().ok, self.repo.check().messages)

    def test_merge_from_main_touching_a_pr_file_passes(self):
        lines = [str(n) for n in range(1, 9)]
        self.repo.git("checkout", "-q", "main")
        self.repo.write("AGENTS.md", "\n".join(lines) + "\n")
        self.repo.base = self.repo.commit("AGENTS.md on main")
        self.repo.git("checkout", "-q", BRANCH)
        self.repo.git("merge", "-q", "--ff-only", "main")
        self.repo.write("AGENTS.md", "\n".join(["line 1 from the PR"] + lines[1:]) + "\n")
        reviewed = self.repo.commit("PR edits line 1")
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.git("checkout", "-q", "main")
        self.repo.write("AGENTS.md", "\n".join(lines[:-1] + ["line 8 from main"]) + "\n")
        self.repo.base = self.repo.commit("someone else edits line 8")
        self.repo.git("checkout", "-q", BRANCH)
        self.repo.git("merge", "-q", "--no-edit", "main")
        self.assertIn("line 8 from main", self.repo.git("show", "HEAD:AGENTS.md"))
        result = self.repo.check()
        self.assertTrue(result.ok, result.messages)

    def test_code_change_hidden_in_a_merge_from_main_fails(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.git("checkout", "-q", "main")
        self.repo.write("billing/other.py", "x = 1\n")
        self.repo.base = self.repo.commit("someone else's PR")
        self.repo.git("checkout", "-q", BRANCH)
        self.repo.git("merge", "-q", "--no-commit", "main")
        self.repo.write("api/app.py", "print('sneaked in')\n")
        self.repo.commit("merge main")
        self.assertFails(self.repo.check(), "Code changed after the review", "  api/app.py")

    def test_conflicting_merge_from_main_needs_a_new_review(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.git("checkout", "-q", "main")
        self.repo.write("api/app.py", "print('main')\n")
        self.repo.base = self.repo.commit("conflicting change on main")
        self.repo.git("checkout", "-q", BRANCH)
        subprocess.run(["git", "-C", self.repo.path, "merge", "-q", "main"], capture_output=True)
        self.repo.write("api/app.py", "print('v2 and main')\n")
        self.repo.commit("resolve by hand")
        self.assertFails(self.repo.check(), "Code changed after the review", "  api/app.py")

    def test_conflict_resolved_to_mains_version_needs_a_new_review(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.git("checkout", "-q", "main")
        self.repo.write("api/app.py", "print('main')\n")
        self.repo.base = self.repo.commit("conflicting change on main")
        self.repo.git("checkout", "-q", BRANCH)
        subprocess.run(["git", "-C", self.repo.path, "merge", "-q", "main"], capture_output=True)
        self.repo.write("api/app.py", "print('main')\n")
        self.repo.commit("take main's side")
        self.assertFails(self.repo.check(), "Code changed after the review", "  api/app.py")

    def test_conflict_only_in_a_review_note_passes(self):
        lines = [str(n) for n in range(1, 9)]
        self.repo.git("checkout", "-q", "main")
        self.repo.write("AGENTS.md", "\n".join(lines) + "\n")
        self.repo.write("reviews/notes.md", "main\n")
        self.repo.base = self.repo.commit("AGENTS.md and a note on main")
        self.repo.git("checkout", "-q", BRANCH)
        self.repo.git("merge", "-q", "--ff-only", "main")
        self.repo.write("AGENTS.md", "\n".join(["line 1 from the PR"] + lines[1:]) + "\n")
        self.repo.write("reviews/notes.md", "branch\n")
        reviewed = self.repo.commit("PR edits line 1 and the note")
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.git("checkout", "-q", "main")
        self.repo.write("AGENTS.md", "\n".join(lines[:-1] + ["line 8 from main"]) + "\n")
        self.repo.write("reviews/notes.md", "main again\n")
        self.repo.base = self.repo.commit("main edits line 8 and the note")
        self.repo.git("checkout", "-q", BRANCH)
        subprocess.run(["git", "-C", self.repo.path, "merge", "-q", "main"], capture_output=True)
        self.repo.write("reviews/notes.md", "branch and main\n")
        self.repo.commit("resolve the note")
        self.assertIn("line 8 from main", self.repo.git("show", "HEAD:AGENTS.md"))
        result = self.repo.check()
        self.assertTrue(result.ok, result.messages)

    def test_non_markdown_under_reviews_counts_as_code(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.write("reviews/helper.py", "import os\n")
        self.repo.commit("code hidden in reviews/")
        self.assertFails(self.repo.check(), "  reviews/helper.py")

    def test_quoted_values_and_uppercase_sha(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": f'"{reviewed.upper()}"', "reviewer": "'Codex, high'",
                           "kind": "code", "verdict": "Pass"})
        self.repo.commit("proof")
        self.assertTrue(self.repo.check().ok)

    # Missing or unreadable proof

    def test_no_proof_fails_with_expected_name(self):
        self.code_change()
        self.assertFails(self.repo.check(), "no review proof file", "-agent-fix-search.md",
                         "separate review agent")

    def test_readme_is_not_a_proof(self):
        self.code_change()
        self.repo.write("reviews/README.md", "---\nkind: docs-only\n---\n")
        self.repo.commit("readme")
        self.assertFails(self.repo.check(), "no review proof file")

    def test_deleted_proof_does_not_count(self):
        self.repo.proof(kind="docs-only")
        self.repo.commit("proof on main")
        self.repo.base = self.repo.git("rev-parse", "HEAD")
        self.repo.git("rm", "-q", PROOF)
        self.repo.write("docs/x.md", "x\n")
        self.repo.commit("delete proof")
        self.assertFails(self.repo.check(), "no review proof file")

    def test_no_front_matter(self):
        self.repo.write(PROOF, "kind: docs-only\n")
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "has no front matter")

    def test_unclosed_front_matter(self):
        self.repo.write(PROOF, "---\nkind: docs-only\n")
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "has no front matter")

    def test_bad_kind(self):
        self.repo.proof(kind="quick")
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), 'kind is "quick"', "kind: code")

    # Code review checks

    def test_verdict_must_be_pass(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "fail"})
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), 'verdict is "fail"')

    def test_reviewer_must_be_set(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "reviewer is empty")

    def test_short_sha_fails(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed[:12], "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "full 40-character SHA")

    def test_unknown_commit_fails(self):
        self.code_change()
        self.repo.proof(**{"reviewed-commit": "a" * 40, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "is not a commit in this repository")

    def test_commit_not_on_branch_fails(self):
        self.code_change()
        self.repo.git("checkout", "-q", "-b", "elsewhere", "main")
        self.repo.write("x.py", "x\n")
        stray = self.repo.commit("elsewhere")
        self.repo.git("checkout", "-q", BRANCH)
        self.repo.proof(**{"reviewed-commit": stray, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "is not in this branch's history", "Review the current code again")

    def test_code_after_review_fails_and_lists_files(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.repo.write("api/app.py", "print('v3')\n")
        self.repo.write("api/new.py", "y\n")
        self.repo.commit("late change")
        self.assertFails(self.repo.check(), "Code changed after the review", "  api/app.py", "  api/new.py",
                         "Run the review again")

    def test_base_commit_as_reviewed_commit_fails(self):
        self.code_change()
        self.repo.proof(**{"reviewed-commit": self.repo.base, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "Code changed after the review", "api/app.py")

    def test_several_problems_reported_together(self):
        self.code_change()
        self.repo.proof(kind="code")
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "verdict is missing", "reviewer is empty", "reviewed-commit is missing")

    # Docs-only checks

    def test_docs_only_with_code_fails_and_lists_files(self):
        self.code_change()
        self.repo.write("docs/a.md", "a\n")
        self.repo.proof(kind="docs-only")
        self.repo.commit("proof")
        result = self.repo.check()
        self.assertFails(result, "not documentation", "  api/app.py", "Run a code review")
        self.assertNotIn("  docs/a.md", "\n".join(result.messages))

    def test_docs_only_deleting_code_fails(self):
        self.repo.git("rm", "-q", "api/app.py")
        self.repo.proof(kind="docs-only")
        self.repo.commit("proof")
        self.assertFails(self.repo.check(), "  api/app.py")

    # Choosing among several proof files

    def test_branch_named_file_wins(self):
        reviewed = self.code_change()
        self.repo.proof(**{"reviewed-commit": reviewed, "reviewer": "r", "kind": "code", "verdict": "pass"})
        self.repo.proof("reviews/2027-02-01-other-branch.md", kind="docs-only")
        self.repo.commit("two proofs")
        result = self.repo.check()
        self.assertTrue(result.ok, result.messages)
        self.assertEqual(result.proof, PROOF)

    def test_branch_match_is_exact(self):
        self.repo.write("docs/a.md", "a\n")
        self.repo.proof("reviews/2027-01-01-fix.md", kind="docs-only")
        self.repo.proof("reviews/2027-01-02-t3-fix.md", kind="quick")
        self.repo.commit("two proofs")
        result = self.repo.check(branch="fix")
        self.assertTrue(result.ok, result.messages)
        self.assertEqual(result.proof, "reviews/2027-01-01-fix.md")

    def test_newest_file_without_branch_match(self):
        self.repo.write("docs/a.md", "a\n")
        self.repo.proof("reviews/2026-12-30-old-name.md", kind="quick")
        self.repo.proof("reviews/2027-01-02-new-name.md", kind="docs-only")
        self.repo.commit("two proofs")
        result = self.repo.check()
        self.assertTrue(result.ok, result.messages)
        self.assertEqual(result.proof, "reviews/2027-01-02-new-name.md")

    def test_slug_replaces_every_slash(self):
        self.assertEqual(rp.branch_slug("t3/a/b"), "t3-a-b")
        self.assertEqual(rp.expected_name("t3/a/b", "2027-01-01"), "reviews/2027-01-01-t3-a-b.md")

    # Command line

    def test_main_exit_codes(self):
        # Run as if outside Actions, so the test's own failing case writes no ::error annotation or
        # job summary into the CI run that executes these tests.
        env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ACTIONS", "GITHUB_STEP_SUMMARY")}
        with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(io.StringIO()):
            self._main_exit_codes()

    def _main_exit_codes(self):
        self.code_change()
        head = self.repo.git("rev-parse", "HEAD")
        argv = ["--repo", self.repo.path, "--base", self.repo.base, "--head", head, "--branch", BRANCH]
        self.assertEqual(rp.main(argv), 1)
        self.repo.proof(**{"reviewed-commit": head, "reviewer": "r", "kind": "code", "verdict": "pass"})
        head = self.repo.commit("proof")
        argv[5] = head
        self.assertEqual(rp.main(argv), 0)
        self.assertEqual(rp.main(["--repo", self.repo.path, "--base", "nope", "--head", head, "--branch", BRANCH]), 2)


if __name__ == "__main__":
    unittest.main()
