# Full-book factory: stable teaching interface

This contract defines the implemented local simulator for Chapters 6-14. It is not a claim that hosted CI or real AI runs have occurred. Commands run from `software-kitchen/companion` with Python 3.11+ on macOS/Linux. No external packages or keys.

## Commands

- `python3 -B factory.py create --root .factory/course --job feature-001 --kind feature --scenario happy --attempts 3`
- `python3 -B factory.py create --root .factory/course --job bug-001 --kind bug --scenario happy --attempts 3`
- `python3 -B factory.py run --root .factory/course --job feature-001` runs until PR_OPEN or BLOCKED. It never approves automatically.
- `python3 -B factory.py run --root .factory/course --job feature-001 --steps 1` performs one stage attempt; restart with the same command/root/job to resume.
- `python3 -B factory.py status --root .factory/course --job feature-001` emits persisted state, counters, candidate and evidence identities.
- `python3 -B factory.py events --root .factory/course --job feature-001` emits the ordered journal.
- `python3 -B factory.py approve --root .factory/course --job feature-001 --actor reader --simulate`
- `python3 -B factory.py merge --root .factory/course --job feature-001 --simulate`
- `python3 -B factory.py release --root .factory/course --job feature-001 --simulate`
- `python3 -B factory.py recheck --root .factory/course --job feature-001` invalidates verification/review/approval and returns an existing candidate to BUILT, preserving retry counters. It cannot reopen MERGED/RELEASED.
- `python3 -B factory.py metrics --root .factory/course` produces local cycle/outcome counters, not production DORA metrics.
- `python3 -B factory.py capstone --root .factory/my-capstone` creates bounded exercise jobs, exercises failure/recovery and the simulated lifecycle, then asserts results. Use a fresh root.
- `python3 -B factory.py evaluate` evaluates recorded structured worker responses; no model/network calls.
- `python3 -B coverage_lab.py demo` reproduces the duplicate-ID counting bug in an original teaching checker, then passes identity-aware validation. Not the proprietary pipeline runtime.
- `python3 -B guardrails_lab.py check --seed 13 --cases 12` checks bounded generated sequences against the real local controller.
- `python3 -B guardrails_lab.py demo --seed 13 --cases 12` mutates the publication freshness guard in a temporary copy, requires the specific violation, restores it and reruns the same cases. Add `--report .runs/guardrails-report.json` to save a report at a fresh path.
- `python3 -B -m unittest discover -s tests -v` executes all companion harness tests.

Supported scenarios: happy, build_fail_once, build_always_fail, review_changes_once, review_always_changes, invalid_plan, verify_fail_once, missing_test. Failure fixtures are explicitly simulated. Retry budget is per stage over the entire job, including rework and process restarts. `--attempts 3` means at most three calls, not three retries plus an initial call.

Crash drill: use `run ... --crash-after-publish` to simulate loss of acknowledgement after the fake remote creates the PR. It exits 75. Resume without that flag. A stable job key makes the remote return the same PR; no duplicate is created. Fake remote data is a separate SQLite file. This demonstrates reconciliation; it does not promise exactly-once behavior from arbitrary external APIs.

States: NEW -> PLANNED -> BUILT -> VERIFIED -> REVIEWED -> PR_OPEN -> APPROVED -> MERGED -> RELEASED. Any failing gate may block. A simulated review request for changes returns to PLANNED so a new isolated build attempt is produced, with budgets preserved. Approval/merge/release commands require explicit --simulate and are local exercises only.

Persistence: root/factory.sqlite stores jobs and ordered events; root/remote.sqlite is the fake PR service; root/jobs/<job-id>/attempt-N is the candidate workspace. A POSIX process lock serializes runners for one root and is released on process death. SQLite transactions persist stage intent/counters before execution and results afterward. This is a local serial service, not a distributed lease implementation. Completed stages are not rerun by normal resume. An interrupted attempt consumes its recorded attempt; a new attempt needs remaining budget. A fresh build attempt uses a new directory and preserves the previous one.

Plan/build/review workers are deterministic fake agents. Build runs real Chapter 4 or 5 test/code checkpoints. The verifier performs real tests and validates the existing evidence packets. The fake reviewer returns labeled simulated findings; it is not independent human judgment. Before publication, approval, merge or release, source identity must still match verified/reviewed evidence. The fake remote tracks source and base identity, invalidates approval on revision changes and requires current approval before simulated merge.

An optional worker response protocol and ToolBroker demonstrate structured-output validation and allowlisted actions. They are NOT an operating-system sandbox. Running arbitrary generated Python on the host remains unsafe: production isolation/credentials/egress are separate requirements. No live model provider adapter or GitHub network operation is part of the core executable course; those are explicitly described integration exercises.

Chapter 13 sequence checks (v1.1.0): seeds 0 through 4294967295, cases 5 through 40. Anchored scenarios cover happy, exhausted, stale publication, lost acknowledgement and transient build failure; cases 6-8 add verifier failure and review rework/exhaustion. Seeded inputs vary product, budget and reopen points; later cases choose among the scenario set. Checks inspect persisted counters, journal, terminal behavior and fake-PR evidence. Reopening connections occurs within one process, not through arbitrary OS crashes. Generated cases are finite, not a proof of all executions. The demo exits 0 only for baseline PASS, specific PUBLICATION_EVIDENCE mutant failure and restored PASS. Check/demo violations exit 1; input/setup failures exit 2. A mutation never edits the source controller. The adoption worksheet is `worksheets/automation-adoption.md`; it is not an authorization mechanism.
