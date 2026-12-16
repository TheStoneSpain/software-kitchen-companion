# The Software Kitchen learning app

Explore **Prepare → Prove → Deliver**, then inspect each block's actor, input,
action, output and gate. The optional Streamlit UI calls the same local factory
controller as the CLI. It adds no live model or GitHub integration.

![The app shows its current state, the selected agent block, the advancement gate and recorded TDD results.](images/app-overview.png)

[Back to the companion overview](../README.md)

## Install and start

Use Python 3.11+ on macOS or Linux. From the repository root:

```bash
cd software-kitchen/companion
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-ui.txt
python -m streamlit run streamlit_app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open the localhost URL printed by Streamlit. Stop with Ctrl+C. Activate the same
environment and repeat the final command on later visits. The pinned direct
dependency is Streamlit 1.68.0; pip resolves its transitive dependencies.
Installation requires internet access. No model key or GitHub token is needed.
The existing CLI course still runs with Python's standard library alone.

## Follow a feature or bug

1. Choose a lab and **Happy path**, then **Start a new run**.
2. **Run planning** validates the authored ticket and acceptance criteria.
3. **Run build and TDD** executes the complete real test sequence using supplied
   teaching checkpoints. Inspect **TDD results**, select RED and read the assertion
   failures. Viewing checkpoints replays recorded evidence; it does not rerun tests
   or pause a builder between RED and GREEN. The code diff is starter → current
   candidate, not the historical code of the selected record.
4. **Run verification** reruns the current suite and checks required test identities,
   the proving RED and current content identity. Inspect **Review gates**.
5. **Run simulated review** applies an authored PASS/CHANGES fixture. It is not an
   independent human or AI review.
6. **Open simulated PR** writes to the fake local service and stops at PR_OPEN.
7. **Simulate approval**, **Simulate merge** and **Simulate release** are separate
   explicit actions. They grant no real authority and deploy nothing.

Feature results: baseline 4 pass; RED 4 intended failures among 8; GREEN 8 pass;
refactor 8 pass. Bug results: baseline 14 pass; RED 4 intended failures among 18;
GREEN 18 pass. The bug fixture has no separate refactor checkpoint. Verification
adds a new test record for either lab.

**Explore a stage** and **Explore a block** only navigate explanations. The action
button operates on the job's actual current state, independently of the block
being viewed. Reading future blocks does not grant permission to execute them.

## Read the recorded results

These screenshots come from the running app with its supplied teaching data.
A build has already completed when a checkpoint is selected. The selected RED
record preserves the earlier failing test output.

### Feature: missing waitlist behavior

Four baseline tests pass. RED runs eight tests and exposes four intended assertion
failures. The later GREEN and refactor checkpoints each pass all eight tests.

![Feature TDD results: baseline PASS, RED FAIL, GREEN PASS and refactor PASS, with the selected RED assertion output.](images/feature-red.png)

### Bug: duplicate promotions

Fourteen baseline tests pass. RED runs eighteen tests and exposes four intended
assertion failures. The fix consumes the queue head; GREEN passes all eighteen.
Use the code-change expander to compare the starter with the current candidate.

![Bug TDD results: fourteen baseline passes, four RED failures among eighteen tests and eighteen GREEN passes, with the duplicate-promotion assertion output.](images/bug-red.png)

## Observe a blocked gate

- **A required test is missing:** the fixture removes a required test after TDD.
  Remaining tests may pass, but verification blocks advancement.
- **Reviewer requests changes once:** an authored finding sends work back to a
  fresh build, verification and review within the original attempt limits.
- **Builder exhausts its retry budget:** choose a limit of 2; after planning,
  request two builds. The job becomes BLOCKED. Restarting cannot grant more calls.
- **Builder fails once, then recovers:** the failed attempt remains in the journal.

![The required-test scenario is BLOCKED. Verification has not passed and the app explains that passing remaining tests cannot authorize advancement.](images/blocked-gate.png)

In this example, a test summary can say PASS while the required evidence gate
remains incomplete. The app removes the advancement action and preserves the
reason and history for inspection.

The retry limit includes the first call and applies per stage for the entire job.
It is not a wall-clock, token or cost budget. Blocked runs retain their history;
after investigation, create a new job rather than resetting their counters.

## Persistence and boundaries

Jobs and the fake PR service live in `software-kitchen/companion/.factory/streamlit`.
The **Resume a saved run** control works after browser or server restarts. A new
run gets a fresh ID without deleting previous runs. Recorded TDD results shown in
the app belong to the current candidate; earlier attempts remain on disk and in
the journal. Downloadable JSON is a local study record, not authenticated evidence.

`SOFTWARE_KITCHEN_DATA_DIR` can select an isolated data directory before startup.
Do not point it at unrelated files. Local runs and environments are gitignored.

This is a **single-user local teaching app**. There is no authentication or
per-user isolation for people sharing one data directory. Bind to localhost as
shown. Public hosting requires a separate isolation, authentication and resource
management design. SQLite and the POSIX lock retain the CLI's macOS/Linux scope.

## Validate

From the activated environment in `software-kitchen/companion`:

```bash
python -B -m unittest discover -s tests -v
python -B -m unittest discover -s ui_tests -v
```

The first suite has 62 standard-library harness tests. The optional second suite
has 4 Streamlit AppTest checks covering feature evidence navigation, bug delivery,
missing-test blocking and restart/resume. GitHub CI runs both on Python 3.11–3.13.

Source map: `streamlit_app.py` renders the UI; `learning_app.py` reads evidence and
delegates actions; `factory_core/engine.py` owns transitions and gates. The app
does not implement a second state machine. See `software-kitchen/diagrams/learning-app.mmd`
and `.svg` for the editable flow and rendered figure.
