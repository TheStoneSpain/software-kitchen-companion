# v1.0.0 - first-edition companion

This release accompanies the first edition of **The Software Kitchen**.

Download `software-kitchen-companion-v1.0.0.zip` and extract it. Open a terminal in the extracted folder and run:

```bash
python3 -B scripts/check_companion.py
```

Requirements: Python 3.11+ on macOS/Linux. Standard library only; no model keys, package installation or external service is required for the labs. Windows is not supported directly because the local factory uses POSIX locking.

Included: runnable feature and bug labs, persisted factory, 51 harness tests, six policy tests, recorded-response evaluation, nine SVG/Mermaid diagrams and reader instructions. Expected capstone: 2 RELEASED, 3 PR_OPEN, 2 BLOCKED; 37 stage attempts. Release/approval/PR states inside the course are simulations.

The optional audit needs a separately supplied reference export. It uses isolated original definitions and fakes, not the original application's complete environment. Private pipeline source, the commercial manuscript and publishing assets are excluded from this repository.

The release asset's SHA-256 is listed in `SHA256SUMS.txt`. The release tag identifies the code version used by the book. Later changes on `main` do not change this edition's instructions.
