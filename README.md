# The Software Kitchen | Community Edition

**Watch a feature or bug move through a software factory, then inspect the evidence behind every decision.**

Runnable examples for *The Software Kitchen: Build Reliable AI-Assisted Factories for Features, Bugs and Pull Requests*.

![The Streamlit app showing the feature lab, Prepare–Prove–Deliver navigation, the builder's responsibilities, its advancement gate and recorded TDD results.](docs/images/app-overview.png)

*Actual app screenshot from a feature run. Tests and saved state are real; agent judgments and remote operations are simulated.*

**[Try Chapter 16](#community-edition-workshop) · [Run the app](#run-the-visual-app) · [Choose your first lab](#choose-your-first-lab) · [Visual walkthrough](docs/learning-app.md) · [Chapters 1-15 release](https://github.com/TheStoneSpain/software-kitchen-companion/releases/tag/v1.2.0)**

## See the whole flow

![Prepare validates a bounded plan. Prove builds with TDD, verifies current evidence and applies a simulated review. Deliver opens a fake PR, then requires separate simulated approval, merge and release. Review changes return to build within budget; incomplete evidence or exhausted attempts block progression.](docs/images/factory-flow.svg)

| Stage | What you explore | What permits advancement |
| --- | --- | --- |
| **1 · Prepare** | Ticket, acceptance criteria and planner responsibilities | The plan matches the accepted teaching ticket |
| **2 · Prove** | Builder, RED/GREEN evidence, verifier and reviewer | Required tests and current evidence; a passing simulated review |
| **3 · Deliver** | Fake PR, approval, merge and release | A separate explicit decision at each lifecycle boundary |

## Get the companion

Use **Python 3.11 or newer on macOS or Linux**. The persisted factory uses POSIX `flock`; Windows is not supported directly. If `python3` is older, use a newer interpreter such as `python3.12` consistently.

For the complete book, including Chapter 16, [download the Community Edition ZIP](https://github.com/TheStoneSpain/software-kitchen-companion/archive/refs/heads/main.zip) and extract it, or clone the repository.

```bash
git clone --depth 1 https://github.com/TheStoneSpain/software-kitchen-companion.git
cd software-kitchen-companion
python3 --version
```

The [v1.2.0 release](https://github.com/TheStoneSpain/software-kitchen-companion/releases/tag/v1.2.0) preserves the simulator and lab code used in Chapters 1-15. If you have that archive, download the Community Edition above to get the additional `community/` directory. You can leave your existing lab runs where they are.

## Community Edition workshop

**Why does the first promotion look right even when the code is broken?** The [Chapter 16 workshop](community/README.md) lets you follow a reviewer from that question to the exact line that causes the next promotion to fail. The [illustrated field guide](community/field-guide.pdf) connects nine [role cards](community/agents/) to eighteen [skills](community/skills/). Start with the [Debugger](community/agents/debugger.md) and [Architect](community/agents/architect.md).

From the repository root, run these offline exercises with Python 3.11 or newer. No model key or extra package is required.

```bash
python3 -B community/kitchen.py brief debugger WK-002
python3 -B community/kitchen.py case q17
python3 -B community/kitchen.py check q17 community/samples/q17.json
python3 -B community/kitchen.py demo
python3 -B community/prepare_examples.py
python3 -B community/test_kitchen.py -v
```

Expect `FINDINGS` for q17. Compare it with h29, which consumes the waiting entry. The demo reads four recorded reviews. The gate exercise checks 26 routing decisions, including when to call the Architect. Neither exercise sends data to a provider, changes a job or authorizes a pull request. Read [the review protocol](community/protocol/review.md) to submit your own assessment.

## Run the visual app

From the repository or extracted archive root:

```bash
cd software-kitchen/companion
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-ui.txt
python -m streamlit run streamlit_app.py \
  --server.address 127.0.0.1 \
  --browser.gatherUsageStats false
```

Open the localhost URL printed in your terminal, usually **http://127.0.0.1:8501**. Stop the server with **Ctrl+C**. On your next visit, activate the environment and repeat the final command.

Streamlit is optional. Its installation needs internet access; the labs use no model key, GitHub token or paid inference service. The UI is a single-user local learning app. Runs persist on your computer and can be reopened through **Resume a saved run**.

## Choose your first lab

| Choose in the sidebar | Product behavior | Start with |
| --- | --- | --- |
| **Feature · add a waiting list** | When seats fill, put the next guest on a waiting list | Happy path, 3 attempts |
| **Bug · repair duplicate promotions** | Remove a guest from the queue when promoting them, so they cannot be promoted twice | Happy path, 3 attempts |

1. Select the lab and **Happy path**, then **Start a new run**.
2. Click **Run planning**, then **Run build and TDD**.
3. In **TDD results**, select **RED** and read the assertion output. Then inspect GREEN and the code diff.
4. Click **Run verification**. Open **Review gates** to see whether the evidence is complete and current.
5. Click **Run simulated review**, then **Open simulated PR**.
6. Try **Simulate approval**, **Simulate merge** and **Simulate release** as separate actions.

**Exploring a stage or block only changes the lesson view. The action button executes work.** A build runs its complete TDD sequence; selecting a checkpoint replays recorded results and does not pause or rerun the builder.

![Feature checkpoints: 4 baseline passes, four failures among 8 RED tests, 8 GREEN passes and 8 refactor passes. Bug checkpoints: 14 baseline passes, four failures among 18 RED tests and 18 GREEN passes. Verification then reruns the current suite.](docs/images/tdd-checkpoints.svg)

The bug fixture has no separate refactor checkpoint. See the [feature and bug screenshots](docs/learning-app.md#read-the-recorded-results) for actual test output.

## Try a blocked gate

After a happy-path run, start a new run with **A required test is missing**. Remaining tests may pass, but verification blocks the job because a required test is absent. Inspect the reason and the evidence together.

Then try **Reviewer requests changes once**, or **Builder exhausts its retry budget** with a limit of 2. A restart preserves consumed attempts. Each new run has its own identity and retains previous jobs. [See the blocked-gate walkthrough](docs/learning-app.md#observe-a-blocked-gate).

## Prefer the terminal?

The command-line course uses only Python's standard library. From the repository root, run its complete check script:

```bash
python3 -B scripts/check_companion.py
```

It checks the nine Community Edition tests, the four review examples and the 26 routing examples alongside the 62-test harness, six policy tests, feature and bug replays, seven-job capstone, seven recorded contract fixtures, duplicate-coverage demonstration and generated-sequence/mutation lab in temporary directories. The optional Streamlit UI checks have a [separate command](docs/learning-app.md#validate).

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
| Chapter 15: walk through the factory, screen by screen | [Run the visual app](#run-the-visual-app) with `software-kitchen/companion/streamlit_app.py`, `learning_app.py` and `factory_core/`; follow the [app guide](docs/learning-app.md) |
| Chapter 16 | [Community Edition workshop](community/README.md) and [field guide](community/field-guide.pdf) |
| Reference case study | `software-kitchen/integrations/reference_policy.py` |
| Editable diagrams | `software-kitchen/diagrams/` contains SVG and Mermaid versions |

Chapter 15 in the revised book follows the feature flow, then the bug flow, through **Prepare → Prove → Deliver**. Its 21 numbered figures and 21 code excerpts connect each action to the responsible role, recorded TDD results, current evidence and the gate that permits the next step. It covers the failing regression, the bug's one-line fix, verification, simulated review, and separate approval, merge and release actions. Use companion **v1.2.0** alongside the chapter.

The Kindle and study editions use actual app screenshots; the paperback uses clearly labeled vector screen transcriptions for readable print. The complete chapter and publication files are maintained separately from this repository; the runnable code and [visual app guide](docs/learning-app.md) are available here.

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
