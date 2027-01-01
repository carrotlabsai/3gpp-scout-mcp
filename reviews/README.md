# Review proofs

Every pull request is reviewed by a separate review agent before it opens or is updated for merge, and it carries proof of that review (the Carrot Labs review-before-PR rule). The required check `review-proof` (`.github/workflows/review-proof.yml`, `scripts/review_proof.py`) reads the proof and fails with what to do when it is missing or invalid.

Add one file per pull request: `reviews/<YYYY-MM-DD>-<branch name with every / replaced by ->.md`, for example `reviews/2027-01-01-t3-fix-search.md`.

```
---
reviewed-commit: <full 40-character SHA of the last commit whose code the reviewer read>
reviewer: <reviewer model, harness, effort>
kind: code            # or docs-only
verdict: pass
---
<short list of findings and how each was resolved, or "No findings.">
```

- `kind: code`: `verdict` is `pass`, `reviewer` is set, `reviewed-commit` is on the branch, and no file other than the `.md` notes in `reviews/` changed after it. Change code after the review and you review again and update the SHA. Merging `main` into the branch afterwards is fine when the merge is clean; a rebase or a hand-resolved conflict needs a new review.
- `kind: docs-only`: needs no other field, and every changed file outside `reviews/` must be `.md`, `.mdc` or `.txt`.
- Start the reviewer with a fresh context. Give it the diff and the task, not your conclusions. Fix its real findings and review again before you write `verdict: pass`.
- Check locally with `python3 scripts/review_proof.py` (base `origin/main`, head `HEAD`).

**This repository is public.** Keep the findings in a proof short and neutral: what was wrong and how it was fixed, never customer names, internal tools, costs or how Scout works inside.

The checker is a copy of Carrot Labs' shared one; change the copies together. This README is never read as a proof.
