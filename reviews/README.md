# Review proofs

Every pull request is reviewed by a separate, independent reviewer before it opens or is updated for merge, and it carries proof of that review (the Carrot Labs review-before-PR rule). The required check `review-proof` (`.github/workflows/review-proof.yml`, `scripts/review_proof.py`) reads the proof and fails with what to do when it is missing or invalid.

Add one file per pull request: `reviews/<YYYY-MM-DD>-<branch name with every / replaced by ->.md`, for example `reviews/2027-01-01-fix-search.md`.

```
---
reviewed-commit: <full 40-character SHA of the last commit whose code the reviewer read>
reviewer: independent review
kind: code            # or docs-only
verdict: pass
---
<short list of findings and how each was resolved, or "No findings.">
```

- `kind: code`: `verdict` is `pass`, `reviewer` is set, `reviewed-commit` is on the branch, and no file other than the `.md` notes in `reviews/` changed after it. Change code after the review and you review again and update the SHA. Merging `main` into the branch afterwards is fine when the merge is clean; a rebase or a hand-resolved conflict needs a new review.
- `kind: docs-only`: needs no other field, and every changed file outside `reviews/` must be `.md`, `.mdc` or `.txt`.
- Give the reviewer only the diff and the task, not your conclusions. Fix its real findings and review again before you write `verdict: pass`.
- Check locally with `python3 scripts/review_proof.py` (base `origin/main`, head `HEAD`).

**This repository is public.** Proofs here are neutral:

- `reviewer` is always `independent review`. Never name a model, harness or effort.
- Findings are outcomes: what was wrong and how it was fixed, a line each. Never name internal tools, models, agents, pipelines or internal repositories, customers or costs, or say how Scout works inside.
- Name the branch neutrally, with no tool or harness prefix, because the proof's file name carries it.
- The checker's docstring and messages show a sample `reviewer` line with a model name and mention a review agent; that wording is for private repositories and does not apply to proofs here.

The checker is a copy of the one named in the Carrot Labs review-before-PR rule; change the copies together. This README is never read as a proof.
