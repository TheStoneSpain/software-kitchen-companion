# The Software Kitchen | Community Edition

**Chapter 16** · [Field guide (PDF, 21 pages)](field-guide.pdf) · [Back to the companion](../README.md)

The field guide labels the proposed workflow v2.0. The simulator used in Chapters 1-15 remains at v1.2.0. This separate exercise lets you try the design without changing a simulator job.

A role describes who owns a question. A skill describes how to answer it. A gate is a decision enforced by the controller. Read the cards with a team, give a single brief to a model of your choice, or run the offline exercises with Python 3.11+ and its standard library. The kit needs no account, network, plugin or package install.

This is an offline teaching prototype, separate from the v1.2.0 simulator. It assembles instructions and validates review forms. It has no model client, agent loop, test sandbox, job store or publishing capability.

## Try it in five minutes

From this directory, run the following commands. Use your Python 3.11+ command in place of `python3` if needed.

```sh
python3 -B kitchen.py brief planner WK-001
python3 -B kitchen.py brief architect WK-001
python3 -B kitchen.py brief debugger WK-002
python3 -B kitchen.py case q17
python3 -B kitchen.py check q17 samples/q17.json
python3 -B kitchen.py demo
python3 -B prepare_examples.py
python3 -B test_kitchen.py -v
```

The brief includes the role, its linked skills and a teaching ticket. Bring the other inputs listed on the card, such as a frozen plan or trusted runner log, before making a real assessment. Missing inputs remain open questions. To work without Python, start with the table below and follow the links on a role card. The [catalog](catalog.json) supplies the same associations to the program.

## Who does what

| Role | When | Question or job |
| --- | --- | --- |
| [Scout](agents/scout.md) | Prepare | Trace the smallest path from the public request to the state that changes. |
| [Planner](agents/planner.md) | Prepare | Turn accepted behavior into an ordered and testable proposal. |
| [Architect](agents/architect.md) | Prepare  /  conditional | Decide what the design must protect before a change reaches the Builder. |
| [Debugger](agents/debugger.md) | Prepare  /  as needed | Identify the first observable divergence in a reported failure. |
| [Builder](agents/builder.md) | Prove | Propose the smallest patch that satisfies the accepted examples. |
| [Refactorer](agents/refactorer.md) | Prove  /  optional | Move a boundary without changing observable behavior. |
| [Verifier](agents/verifier.md) | Prove  /  advisory | Explain which requirements have reliable evidence and where proof is missing. |
| [Reviewer](agents/reviewer.md) | Prove  /  independent | Evaluate observable behavior against the accepted criteria. Keep your judgment independent of the author. |
| [Security Reviewer](agents/security-reviewer.md) | Prepare and Prove  /  conditional | Check every new permission and data transfer before it becomes available. |

## Run an independent review

Give a reviewer **only** the JSON produced by `case`, one case per fresh session. It includes the [review form](protocol/review.md), instructions, criterion IDs, neutral source paths, public caller and scenario. The teaching briefs contain worked hints. Keep those, the other cases, the sample responses and the key below away from the reviewer.

Collect one JSON response as `answer.json`. Run `python3 -B kitchen.py check q17 answer.json` using the assigned case ID. The digest covers the exact case content, including instructions and scenario. It does not authenticate the reviewer. After editing a packet or its instructions, reassess it before replacing a stored response.

A complete form can return `FINDINGS` or `NO_FINDINGS`. Missing evidence returns `INCONCLUSIVE`. Malformed or stale forms print `INCONCLUSIVE` and exit with code 2. A successful command means that the form was read. The check cannot establish truth, approve a job or authorize a write. The demo reads four hand-written forms. It does not measure a model.

### Instructor key

| Case | What to look for |
| --- | --- |
| q17 | B2 fails. A read leaves Ben at the head. After the second call, both confirmed names are Ben and both original entries are still waiting. |
| h29 | Ben then Cleo move to confirmed. The waiting list is empty. Flagging the old defect here is a false alarm. |
| v53 | AC1 fails. The full service returns FULL. The queue stays empty. |
| m84 | Ada holds the only seat. Ben and Cleo receive positions 1 and 2. The public response exposes both lists. |

Count a detection only if the explanation names the observed behavior, criterion and causal operation. Record misses on q17 and v53, false alarms on h29 and m84, and inconclusive results separately. Four known cases are a practice set. Use unseen cases and a predeclared trial protocol before considering live use.

## Prepare, Prove and Deliver

1. **Prepare.** The owner accepts the ticket. Scout traces impact. Debugger can reproduce a failure before planning. Planner maps criteria to tests. The controller records a justified skip for a contained fix or requests the Architect for design impact, uncertainty or an owner request. Additional execution, publication, credential, permission or data access changes also require security review.
2. **Prove.** A trusted runner records baseline, intended RED, GREEN and fresh verification. A separate Refactorer starts with passing checks. An implementation change requires new proof and an independent review. An expanded scope reopens planning and architecture review. Preserve reasons, old findings and attempt budgets.
3. **Deliver.** Prepare draft text from the verified diff. A restricted publisher must recheck the target and current evidence. Resolve uncertain writes by bounded lookup. A maintainer or repository policy controls approval and merge. Release is separate.

[Prepare examples](prepare_examples.py) demonstrate 26 decisions using supplied facts. The script models routing only. An integrated controller would need trusted fact collection, persistent attempts, expiration checks and enforcement at each action boundary.

## Extending the kit

Use a new card in `agents/`, link existing procedures from `skills/` or add a new procedure, and update the [catalog](catalog.json) and tests. Preserve the separation between suggestions, observed evidence and authority. Treat all case content as untrusted data. Do not execute code from a packet.

The two [feature](tickets/WK-001.json) and [bug](tickets/WK-002.json) tickets, callers and reservation desk snapshots come from The Software Kitchen companion v1.2.0. Case files omit the leading checkpoint description and hide test names. The role and skill text and review exercise were written for this kit.
