"""Worked examples of the proposed Prepare decision. Run with Python 3.11+.

The inputs stand for observations supplied by a trusted controller. This file
does not discover impact, charge attempts, persist decisions or grant access.
"""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Plan:
    job: str
    ticket: str
    base: str
    tree: str
    draft: str
    scope: str
    policy: str
    impact: tuple[str, ...]
    owner_requires_review: bool = False


@dataclass(frozen=True)
class Assessment:
    plan: Plan
    recommendation: str
    complete: bool = True
    open_blockers: bool = False


def route(plan, assessment=None, *, architect_attempts_left=1, planning_attempts_left=1,
          security_clearance=None, scope_expanded=False, owner_question=False):
    """Model the decision using remaining calls after all prior attempts.

    The counters describe different stages. A current, complete final reply
    can still clear the gate when the last permitted call has been consumed.
    """
    if not isinstance(plan, Plan) or any(type(flag) is not bool for flag in
            (scope_expanded, owner_question, plan.owner_requires_review)):
        return 'HOLD', 'Invalid routing flags'
    if any(type(n) is not int or n < 0 for n in (architect_attempts_left, planning_attempts_left)):
        return 'HOLD', 'Invalid attempt budget'
    if assessment is not None and (
        not isinstance(assessment, Assessment) or type(assessment.complete) is not bool
        or type(assessment.open_blockers) is not bool
    ):
        return 'HOLD', 'Invalid assessment fields'
    if owner_question:
        return 'HOLD', 'Owner must settle a change in behavior'
    if scope_expanded:
        if not planning_attempts_left or not architect_attempts_left:
            return 'HOLD', 'Expanded scope needs both a new plan and design review'
        return 'REVISE', 'Actual changes exceed the plan. Reassess impact'
    fields = (plan.job, plan.ticket, plan.base, plan.tree, plan.draft, plan.scope, plan.policy)
    if (not isinstance(plan.impact, tuple) or not plan.impact
            or any(not isinstance(s, str) or not s.strip() for s in (*fields, *plan.impact))):
        return 'HOLD', 'Missing routing evidence'
    known = {'contained', 'unknown', 'provider', 'interface', 'storage',
             'concurrency', 'recovery', 'test-policy', 'execution',
             'permissions', 'credentials', 'publication', 'data-access'}
    if set(plan.impact) - known or ('contained' in plan.impact and len(plan.impact) > 1):
        return 'HOLD', 'Unrecognized or contradictory impact classification'
    if (plan.impact == ('contained',) and not plan.owner_requires_review
            and (assessment is None or assessment.plan != plan)):
        return 'SKIPPED', 'Contained scope under the current policy'
    if assessment is None or assessment.plan != plan:
        if not architect_attempts_left:
            return 'HOLD', 'No current assessment and no remaining attempt'
        return 'NEEDS_ARCHITECT', 'Owner request, design impact or uncertain scope'
    if not assessment.complete or assessment.recommendation not in ('clear', 'revise'):
        return 'HOLD', 'Incomplete or invalid response'
    if assessment.open_blockers or assessment.recommendation == 'revise':
        if not planning_attempts_left or not architect_attempts_left:
            return 'HOLD', 'Design issues remain and a required stage is exhausted'
        return 'REVISE', 'Resolve findings and submit the revised plan'
    if 'unknown' in plan.impact:
        return 'HOLD', 'Resolve uncertainty and update the scope before clearance'
    if {'execution', 'permissions', 'credentials', 'publication', 'data-access'} & set(plan.impact):
        if security_clearance != plan:
            return 'HOLD', 'Security review is missing or stale'
    return 'CLEARED', 'Current design checks are complete'


def examples():
    bug = Plan('job-1', 'WK-002-v1', 'b1', 't1', 'p1', 'queue only', 'v1', ('contained',))
    provider = Plan('job-2', 'AI-01-v1', 'b1', 't1', 'p2', 'review provider', 'v1',
                    ('interface', 'provider', 'credentials'))
    approved = Assessment(provider, 'clear')
    unclear = replace(bug, impact=('unknown',))
    cases = [
        ('Queue correction', 'SKIPPED', bug, None, {}),
        ('Explicit owner request', 'NEEDS_ARCHITECT', replace(bug, owner_requires_review=True), None, {}),
        ('Missing scope facts', 'HOLD', replace(bug, impact=()), None, {}),
        ('Unrecognized impact', 'HOLD', replace(bug, impact=('unclassified',)), None, {}),
        ('Contained but open blocker', 'REVISE', bug, Assessment(bug, 'clear', open_blockers=True), {}),
        ('Uncertain impact', 'NEEDS_ARCHITECT', unclear, None, {}),
        ('Still uncertain after review', 'HOLD', unclear, Assessment(unclear, 'clear'), {}),
        ('New provider', 'NEEDS_ARCHITECT', provider, None, {}),
        ('New public behavior', 'NEEDS_ARCHITECT', replace(bug, ticket='WK-001-v1',
                                                         scope='waitlist', impact=('interface',)), None, {}),
        ('Design needs revision', 'REVISE', provider, Assessment(provider, 'revise'), {}),
        ('Clear with blocker', 'REVISE', provider, replace(approved, open_blockers=True), {}),
        ('Partial report', 'HOLD', provider, replace(approved, complete=False), {}),
        ('String instead of boolean', 'HOLD', provider, replace(approved, complete='false'),
         {'security_clearance': provider}),
        ('Missing blocker flag', 'HOLD', provider, replace(approved, open_blockers=None),
         {'security_clearance': provider}),
        ('Changed draft on resume', 'NEEDS_ARCHITECT', replace(provider, draft='p3'), approved, {}),
        ('New policy on recheck', 'NEEDS_ARCHITECT', replace(provider, policy='v2'), approved, {}),
        ('Existing skip, broader diff', 'REVISE', bug, None, {'scope_expanded': True}),
        ('Drift without planning budget', 'HOLD', bug, None,
         {'scope_expanded': True, 'planning_attempts_left': 0}),
        ('Drift without review budget', 'HOLD', bug, None,
         {'scope_expanded': True, 'architect_attempts_left': 0}),
        ('No remaining planning call', 'HOLD', provider, Assessment(provider, 'revise'),
         {'planning_attempts_left': 0}),
        ('Final attempt interrupted', 'HOLD', provider, None, {'architect_attempts_left': 0}),
        ('Invalid budget', 'HOLD', provider, None, {'architect_attempts_left': True}),
        ('Owner question', 'HOLD', bug, None, {'owner_question': True}),
        ('No security decision', 'HOLD', provider, approved, {}),
        ('Stale security review', 'HOLD', provider, approved, {'security_clearance': bug}),
        ('Both reviews current', 'CLEARED', provider, approved,
         {'security_clearance': provider, 'architect_attempts_left': 0}),
    ]
    for label, expected, plan, assessment, flags in cases:
        decision, reason = route(plan, assessment, **flags)
        if decision != expected:
            raise AssertionError(f'{label} expected {expected}, observed {decision}')
        print(f'{label:31} {decision:17} {reason}')
    print(f'{len(cases)} proposed routing examples matched. No jobs were changed.')


if __name__ == '__main__':
    examples()
