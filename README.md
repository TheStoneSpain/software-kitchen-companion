# The Software Kitchen - companion code

Runnable examples for **The Software Kitchen: Build Reliable AI-Assisted Factories for Features, Bugs and Pull Requests**.

The revised first edition (16 December 2026) uses [release v1.2.0](https://github.com/TheStoneSpain/software-kitchen-companion/releases/tag/v1.2.0). Use that release to follow the book; `main` can receive later changes.

## Start here

Use Python **3.11 or newer** on macOS or Linux. The command-line course uses only Python's standard library. No package installation, model key or external service is needed. The persisted factory uses POSIX `flock`; Windows is not supported directly.

Download the ZIP from the release page and extract it, or clone the matching tag:

```bash
git clone --branch v1.2.0 --depth 1 \
  https://github.com/TheStoneSpain/software-kitchen-companion.git
cd software-kitchen-companion
python3 --version
```

From the repository or extracted archive root, run all checks:

```bash
python3 -B scripts/check_companion.py
```

This command uses temporary directories and can be repeated. It runs the 62-test harness, six policy tests, feature and bug replays, seven-job capstone, seven recorded contract fixtures, the duplicate-coverage demonstration and the generated-sequence/mutation lab.

## Optional interactive app

Explore **Prepare → Prove → Deliver** in your browser. Select each block to see the responsible role, inputs, action, output and gate. Run either lab, inspect recorded TDD checkpoints, trigger blocked scenarios, and make separate simulated approval and merge decisions.

The optional app requires Streamlit. [Install and follow the walkthrough](docs/learning-app.md). The CLI needs no third-party packages.

## Follow the book chapter by chapter

The `software-kitchen/companion` layout matches the book's paths. From the repository root:

```bash
cd software-kitchen/companion
python3 -B lab.py demo --workspace .runs/my-first-feature
python3 -B bug_lab.py demo --workspace .runs/my-first-bug
python3 -B factory.py capstone --root .factory/my-capstone
python3 -B factory.py evaluate
python3 -B coverage_lab.py demo
python3 -B guardrails_lab.py demo --seed 13 --cases 12
python3 -B -m unittest discover -s tests -v
```

Choose fresh workspace/root names when repeating an individual demo. An expected RED assertion failure is part of the TDD replay; the outer demo command succeeds only when the expected sequence completes.

| Reading | Files and exercise |
| --- | --- |
| Chapter 4: feature | `software-kitchen/companion/lab.py`, `fixtures/`, `checkpoints/` |
| Chapter 5: bug | `software-kitchen/companion/bug_lab.py`, `bug/` |
| Chapters 6-12: factory | `software-kitchen/companion/factory.py`, `factory_core/`, `FACTORY_CONTRACT.md` |
| Chapter 13: test the gate | `software-kitchen/companion/coverage_lab.py` and `guardrails_lab.py` |
| Chapter 14: capstone | `factory.py capstone` |
| Reference case study | `software-kitchen/integrations/reference_policy.py` |
| Editable diagrams | `software-kitchen/diagrams/` contains SVG and Mermaid versions |

Run the standalone publication-policy exercise from the repository root:

```bash
python3 -B software-kitchen/integrations/reference_policy.py demo
```

## What executes and what is simulated

Product tests execute real local code. The coordinator persists real local state and validates local evidence. Agent judgments, PR operations, approval, merge and release in the labs are simulations. The automatic runner stops at `PR_OPEN`; later lifecycle commands explicitly require `--simulate`. None of the course commands publishes a real PR or deploys a service.

The capstone should end with **2 RELEASED, 3 PR_OPEN, 2 BLOCKED and 37 stage attempts**. The two RELEASED jobs use simulated lifecycle actions. Feature checkpoints: 4 baseline passes, four intended RED failures among 8 tests, 8 GREEN passes, 8 refactor passes. Bug checkpoints: 14 baseline passes, four intended RED failures among 18 tests, 18 GREEN passes.

## Optional private-reference audit

Owners of the reference source export can run:

```bash
python3 -B software-kitchen/tools/audit_reference.py \
  --reference /path/to/pbi-delivery-pipeline \
  --output /tmp/reference-pipeline-verification.json
```

This probes selected original definitions with explicit fakes for external dependencies. It does not run the original application or full pytest suite, modify that source, launch an agent or create a remote PR. The export is not included and is not needed for any core lab. Do not use the probe as a sandbox for arbitrary untrusted code.

## Changes and reproducibility

See [CHANGELOG.md](CHANGELOG.md), [release notes](docs/release-v1.2.0.md) and [the command contract](software-kitchen/companion/FACTORY_CONTRACT.md). When reporting a problem, include your release tag, OS, Python version, command and observed result. Remove personal data from logs before posting.

The repository's GitHub Actions checks run on Ubuntu with Python 3.11, 3.12 and 3.13. Release automation packages the tagged commit after those checks pass. That repository automation is separate from the simulated factory taught by the course.

No open-source reuse license has been selected for this edition. Publication of the repository does not add a license grant. The commercial manuscript and publication files are maintained separately.

## Added in v1.1.0

The Chapter 13 guardrail lab runs bounded generated sequences through the real local controller and observes counters, journal, restart persistence and current publication evidence. Its mutation demo disables one freshness check in a temporary copy, requires a PUBLICATION_EVIDENCE failure, restores the copy and reruns the same cases. No source controller is changed. `check` and `demo` accept `--seed`, `--cases` (5-40), and an optional fresh `--report` path.

`software-kitchen/companion/worksheets/automation-adoption.md` records outcomes, scope, evidence, measures and an owner decision about unattended work. Two new SVG/Mermaid diagrams explain the mutation check and adoption decision. Connection reopens and the explicit crash hook are limited simulations; they do not prove arbitrary crash or distributed recovery behavior.

The earlier v1.0.0 release remains available for the 11 December files. The factory engine and its existing lifecycle contract are unchanged.

## Added in v1.2.0

The optional Streamlit learning app uses the existing factory controller. It adds 7 harness tests and 4 UI tests, a three-stage diagram, persisted-run selection and an evidence download. Build executes the complete TDD sequence; checkpoint selection replays the recorded results. See [the app guide](docs/learning-app.md) for boundaries and failure exercises. The local UI is intended for one learner.
