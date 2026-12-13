# v1.1.0 - generated sequence and mutation lab

Companion for the revised first edition of **The Software Kitchen**, prepared 13 December 2026.

## New learning material

- `guardrails_lab.py check --seed 13 --cases 12`: bounded sequences exercise the actual local controller, real lab tests, persisted state and fake remote.
- `guardrails_lab.py demo --seed 13 --cases 12`: original PASS, deliberate publication-guard mutation detected as PUBLICATION_EVIDENCE, restored PASS. The mutation occurs only in a temporary copy.
- Four new harness tests (55 total), plus the existing six standalone policy tests.
- Automation adoption worksheet and two editable SVG/Mermaid diagrams.

The controller implementation and all existing command behavior are unchanged. The seven-job capstone still finishes with 2 RELEASED, 3 PR_OPEN, 2 BLOCKED and 37 attempts. Product tests execute; agent judgments, PRs and approvals remain simulations. Reopening connections is not arbitrary process-crash testing, and generated cases are not exhaustive proof.

## Run

Extract the release ZIP, enter its outer folder, then run:

```bash
python3 -B scripts/check_companion.py
```

Python 3.11+ on macOS/Linux; standard library only. Individual lab commands run from `software-kitchen/companion`.

Use the SHA256SUMS.txt asset to verify the ZIP. Release automation publishes only after the Python 3.11/3.12/3.13 checks pass. The previous v1.0.0 release remains intact. Private pipeline source and the commercial manuscript are excluded.
