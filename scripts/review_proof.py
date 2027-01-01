#!/usr/bin/env python3
"""Check that a pull request carries proof of a review done before it opened (DEC-2027-02).

Every PR adds one file under reviews/, named
reviews/<YYYY-MM-DD>-<branch with every / replaced by ->.md, with front matter:

    ---
    reviewed-commit: <full SHA of the last commit whose code the reviewer read>
    reviewer: <reviewer model, harness, effort>
    kind: code            # or docs-only
    verdict: pass
    ---

A docs-only file needs only `kind: docs-only`. The format is in reviews/README.md.

Usage (the review-proof workflow passes the PR's SHAs and branch):

    python3 scripts/review_proof.py --base BASE_SHA --head HEAD_SHA --branch BRANCH

Locally the defaults are origin/main, HEAD and the current branch. Standard library only.
Exit 0 when the proof is valid, 1 when it is missing or invalid, 2 on a usage or git error.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone

REVIEWS_DIR = "reviews/"
README = "reviews/README.md"
DOC_SUFFIXES = (".md", ".mdc", ".txt")
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})-")
KINDS = ("code", "docs-only")
HOW_TO = "The format is in reviews/README.md."


class GitError(Exception):
    pass


def git(repo: str, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc


def branch_slug(branch: str) -> str:
    return branch.strip().replace("/", "-")


def expected_name(branch: str, date: str = "YYYY-MM-DD") -> str:
    return f"{REVIEWS_DIR}{date}-{branch_slug(branch)}.md"


def in_reviews(path: str) -> bool:
    """Review notes are exempt from the code checks; any other file type under reviews/ counts as code."""
    return path.startswith(REVIEWS_DIR) and path.endswith(".md")


def is_doc(path: str) -> bool:
    return path.lower().endswith(DOC_SUFFIXES)


def is_proof_candidate(path: str) -> bool:
    return in_reviews(path) and path != README and path.endswith(".md")


def parse_front_matter(text: str) -> dict[str, str] | None:
    """Return the `key: value` pairs between the opening and closing `---`, or None."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fields: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        value = re.sub(r"\s+#.*$", "", value).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1].strip()
        fields[key.strip().lower()] = value
    return None


def changed_files(repo: str, base: str, head: str) -> dict[str, str]:
    """Paths the PR changes (merge base to head), each with its status letter (A, M, D, T)."""
    merge_base = git(repo, "merge-base", base, head).stdout.strip()
    out = git(repo, "diff", "--name-status", "--no-renames", "-z", merge_base, head).stdout
    parts = [p for p in out.split("\0") if p]
    return {parts[i + 1]: parts[i][0] for i in range(0, len(parts) - 1, 2)}


def last_touched(repo: str, head: str, path: str) -> int:
    out = git(repo, "log", "-1", "--format=%ct", head, "--", path, check=False).stdout.strip()
    return int(out) if out.isdigit() else 0


def pick_proof(repo: str, head: str, candidates: list[str], branch: str) -> str:
    """The file named for the branch if there is one, otherwise the newest."""
    slug = branch_slug(branch)

    def named_for_branch(path: str) -> bool:
        m = DATE_PREFIX.match(path[len(REVIEWS_DIR):])
        return bool(slug and m and path[len(REVIEWS_DIR) + m.end():] == f"{slug}.md")

    pool = [p for p in candidates if named_for_branch(p)] or candidates

    def newest(path: str) -> tuple[str, int, str]:
        m = DATE_PREFIX.match(path[len(REVIEWS_DIR):])
        return (m.group(1) if m else "", last_touched(repo, head, path), path)

    return max(pool, key=newest)


@dataclass
class Result:
    ok: bool
    proof: str | None = None
    kind: str | None = None
    messages: list[str] = field(default_factory=list)


def code_changed_since(repo: str, base: str, head: str, reviewed: str) -> list[str]:
    """Files outside the review notes whose content at head differs from what the reviewer read.

    Merging main into the branch after the review is allowed: head is compared with the reviewed
    commit merged with main as of the PR's merge base, so main's own changes do not count.
    """
    def outside(names: str) -> list[str]:
        return sorted(p for p in names.split("\0") if p and not in_reviews(p))

    late = outside(git(repo, "diff", "--name-only", "--no-renames", "-z", reviewed, head).stdout)
    if not late:
        return []
    merge_base = git(repo, "merge-base", base, head).stdout.strip()
    if git(repo, "merge-base", "--is-ancestor", merge_base, reviewed, check=False).returncode == 0:
        return late  # main was not merged in after the review
    merged = git(repo, "merge-tree", "--write-tree", "--name-only", "--no-messages", "-z",
                 reviewed, merge_base, check=False)
    parts = [p for p in merged.stdout.split("\0") if p]
    if merged.returncode not in (0, 1) or not parts:
        return late  # no merge to compare with (git older than 2.38): count every changed file
    tree, conflicted = parts[0], parts[1:]
    # A conflict in code was resolved by hand, and nobody reviewed the resolution, whatever it
    # kept. Conflicts in the review notes do not matter: the notes are not code.
    hand_resolved = [p for p in conflicted if not in_reviews(p)]
    if hand_resolved:
        return sorted(set(late) | set(hand_resolved))
    return outside(git(repo, "diff", "--name-only", "--no-renames", "-z", tree, head).stdout)


def fail(proof: str | None, kind: str | None, *messages: str) -> Result:
    return Result(False, proof, kind, list(messages))


def check(repo: str, base: str, head: str, branch: str) -> Result:
    changes = changed_files(repo, base, head)
    candidates = sorted(p for p, status in changes.items() if status != "D" and is_proof_candidate(p))
    if not candidates:
        return fail(None, None,
                    "This pull request has no review proof file.",
                    "Start a separate review agent on your changes, fix what it finds, then add "
                    f"{expected_name(branch, datetime.now(timezone.utc).strftime('%Y-%m-%d'))} "
                    "with its front matter and push it. "
                    "A pull request that changes only documentation adds a file with kind: docs-only instead. "
                    + HOW_TO)

    proof = pick_proof(repo, head, candidates, branch)
    text = git(repo, "show", f"{head}:{proof}").stdout
    fields = parse_front_matter(text)
    if fields is None:
        return fail(proof, None,
                    f"{proof} has no front matter.",
                    "Start the file with a line of three dashes, then the key: value lines, "
                    "then another line of three dashes. " + HOW_TO)

    kind = fields.get("kind", "").lower()
    if kind not in KINDS:
        shown = f'"{fields.get("kind")}"' if fields.get("kind") else "missing"
        return fail(proof, None,
                    f"{proof}: kind is {shown}.",
                    "Set kind: code after a code review, or kind: docs-only when the pull request "
                    "changes only .md, .mdc or .txt files. " + HOW_TO)

    outside = sorted(p for p in changes if not in_reviews(p))

    if kind == "docs-only":
        not_docs = [p for p in outside if not is_doc(p)]
        if not_docs:
            return fail(proof, kind,
                        f"{proof} says docs-only, but this pull request changes files that are not "
                        "documentation (.md, .mdc or .txt):",
                        *[f"  {p}" for p in not_docs],
                        "Run a code review with a separate review agent, then change the proof to "
                        "kind: code with reviewed-commit, reviewer and verdict. " + HOW_TO)
        return Result(True, proof, kind, [
            f"{proof}: docs-only proof is valid; every changed file is documentation."])

    problems: list[str] = []
    verdict = fields.get("verdict", "").lower()
    if verdict != "pass":
        shown = f'"{fields.get("verdict")}"' if fields.get("verdict") else "missing"
        problems.append(f"verdict is {shown}. Fix the review's findings, review again, "
                        "and set verdict: pass only when the reviewer passes the change.")
    if not fields.get("reviewer"):
        problems.append("reviewer is empty. Name the reviewer's model, harness and effort, "
                        "for example: reviewer: Claude Opus 5.5, Claude Code subagent, high.")

    reviewed = fields.get("reviewed-commit", "").lower()
    if not FULL_SHA.match(reviewed):
        shown = f'"{fields.get("reviewed-commit")}"' if fields.get("reviewed-commit") else "missing"
        problems.append(f"reviewed-commit is {shown}. Set it to the full 40-character SHA of the "
                        "last commit whose code the reviewer read (git rev-parse HEAD before you add "
                        "the proof file).")
    elif git(repo, "cat-file", "-e", f"{reviewed}^{{commit}}", check=False).returncode != 0:
        problems.append(f"reviewed-commit {reviewed} is not a commit in this repository. Push the "
                        "commit the reviewer read, or set reviewed-commit to a commit on this branch.")
    elif git(repo, "merge-base", "--is-ancestor", reviewed, head, check=False).returncode != 0:
        problems.append(f"reviewed-commit {reviewed} is not in this branch's history, which happens "
                        "after a rebase or an amended commit. Review the current code again and set "
                        "reviewed-commit to the new SHA.")
    else:
        late = code_changed_since(repo, base, head, reviewed)
        if late:
            problems.append(f"Code changed after the review at {reviewed[:12]}:")
            problems.extend(f"  {p}" for p in late)
            problems.append("Run the review again on the current head, fix what it finds, and set "
                            "reviewed-commit to the commit it read.")

    if problems:
        return fail(proof, kind, f"{proof}: the code review proof is not valid.", *problems, HOW_TO)
    return Result(True, proof, kind, [
        f"{proof}: code review by {fields['reviewer']} at {reviewed[:12]} is valid; "
        "no code changed since."])


def current_branch(repo: str) -> str:
    return git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--base", default="origin/main", help="PR base commit (default origin/main)")
    ap.add_argument("--head", default="HEAD", help="PR head commit (default HEAD)")
    ap.add_argument("--branch", help="PR branch name (default the current branch)")
    ap.add_argument("--repo", default=".", help="repository path (default .)")
    args = ap.parse_args(argv)
    try:
        branch = args.branch or current_branch(args.repo)
        result = check(args.repo, args.base, args.head, branch)
    except GitError as exc:
        print(f"review-proof could not read the repository: {exc}", file=sys.stderr)
        return 2

    text = "\n".join(result.messages)
    print(text)
    if not result.ok and os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::error title=review-proof::{result.messages[0]}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(f"## review-proof: {'passed' if result.ok else 'failed'}\n\n```\n{text}\n```\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
