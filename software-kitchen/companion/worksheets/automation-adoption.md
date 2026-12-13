# Automation adoption decision record

Copy this worksheet for one task class and one observation period. This document grants no authority by itself. Use actual project evidence; the course's fake-worker results are not a production reliability estimate.

## 1. Outcome and present bottleneck

- Product or service outcome:
- Repeated task class and excluded work:
- Current manual workflow and bottleneck evidence:
- Why existing scripts/CI are insufficient, if they are:
- Owner and review date:

## 2. Scope and authority

- Proposed stage: supervised / bounded candidate creation / bounded PR creation / selected unattended merge
- Allowed repository, modules, tools and environments:
- Task/attempt/time/cost limits and where each is enforced:
- Who may authorize publication, merge and deployment:
- Required current evidence and repository protections:
- Stop/escalation conditions and responsible person:
- Suspend/resume procedure and rollback or recovery procedure:

## 3. Evidence before the trial

- Reproducible baseline command and result:
- Relevant RED regression and final GREEN result:
- Missing/stale/blocking evidence rejection cases:
- Generated-sequence and selected mutation results:
- Restart and remote duplicate-operation recovery results:
- Live-worker evaluation task set, model/tool/policy versions and all trial outcomes:
- Credential/isolation checks in the intended execution environment:

## 4. Measures agreed before observing results

For each row, define the population, time window, target or stopping threshold and evidence source. Include all attempted tasks, including blocked and rejected ones.

| Measure | Definition / denominator | Baseline | Trial | Evidence |
| --- | --- | --- | --- | --- |
| Accepted changes | Accepted tasks / all attempted tasks | | | |
| Human review effort | Review minutes per attempted task | | | |
| Rework | Rounds and reasons per attempted task | | | |
| Escaped defects | Linked defects per accepted change, with observation window | | | |
| Elapsed time | Start-to-decision, with waiting separated when available | | | |
| Cost | All model/compute/tool spend and human effort basis | | | |
| Correct blocking | Blocked cases reviewed, with intended/unintended reasons | | | |

These local measures are not automatically DORA production metrics. A finite sample with no observed defect is not proof of zero risk.

## 5. Decision and re-evaluation

- Evidence links and unresolved limitations:
- Decision: retain current stage / run a bounded trial / expand within stated scope / suspend
- Authorized owner, date and exact scope:
- Monitoring and next review date:
- Changes that require re-evaluation (model, tool, policy, task class):
- Actual outcome and corrective action after the review:
