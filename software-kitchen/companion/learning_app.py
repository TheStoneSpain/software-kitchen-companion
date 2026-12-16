"""Read models and explicit actions for the optional local learning interface.

No Streamlit import and no second workflow engine. All mutations go through Factory.
"""
from contextlib import contextmanager
import difflib
import hashlib
import json
from pathlib import Path
from uuid import uuid4

import lab
from factory_core.engine import Factory, STAGES
from factory_core import workers


SCENARIOS = {
    'happy': 'Happy path',
    'missing_test': 'A required test is missing',
    'review_changes_once': 'Reviewer requests changes once',
    'build_always_fail': 'Builder exhausts its retry budget',
    'build_fail_once': 'Builder fails once, then recovers',
}
PHASES = ('1 · Prepare', '2 · Prove', '3 · Deliver')
BLOCKS = {
    'Plan': {'phase': 0, 'actor': 'Owner + simulated planner',
             'input': 'The feature or bug ticket and four acceptance criteria.',
             'action': 'Return the authored plan and validate it against the teaching ticket.',
             'output': 'plan.json and its content identity.',
             'gate': 'The plan must match the accepted ticket exactly.', 'chapter': 'Chapters 2, 4–6'},
    'Build / TDD': {'phase': 1, 'actor': 'Simulated builder + real Python test runner',
                    'input': 'The validated plan and a fresh candidate workspace.',
                    'action': 'Run the baseline, add tests, observe the expected RED, apply the authored repair and run GREEN. The feature also runs a refactor checkpoint.',
                    'output': 'Candidate code, test records and captured assertion output.',
                    'gate': 'A setup error is not RED. Only the expected regression failures count; subsequent tests must pass.', 'chapter': 'Chapters 4–5'},
    'Verify': {'phase': 1, 'actor': 'Deterministic verifier',
               'input': 'The current candidate, ticket and recorded test history.',
               'action': 'Rerun the suite and validate baseline, RED, required test identities and current source identity.',
               'output': 'A verification packet tied to this candidate.',
               'gate': 'Passing remaining tests cannot compensate for a missing required test.', 'chapter': 'Chapters 6–7'},
    'Review': {'phase': 1, 'actor': 'Simulated reviewer',
               'input': 'The verified candidate identity and authored review scenario.',
               'action': 'Return PASS or CHANGES. This is a fixed fixture, not an independent AI judgment.',
               'output': 'A review with findings and the reviewed content identity.',
               'gate': 'PASS must reference current evidence and contain no unresolved blocking finding. CHANGES returns work to the builder within the original budget.', 'chapter': 'Chapters 5–6, 9'},
    'Open PR': {'phase': 2, 'actor': 'Publisher + fake PR service',
                'input': 'Current verification and a passing current review.',
                'action': 'Create or reconcile a local fake PR using the stable job identity.',
                'output': 'A fake PR number stored in SQLite.',
                'gate': 'Stale evidence blocks publication. Automatic execution ends at PR_OPEN.', 'chapter': 'Chapters 9, 12'},
    'Approve': {'phase': 2, 'actor': 'Reader acting as simulated approver',
                'input': 'The open fake PR and current review evidence.',
                'action': 'Make a separate, explicit simulated approval decision.',
                'output': 'An approval tied to the candidate and base identities.',
                'gate': 'Opening a PR grants no approval. This button grants no real repository authority.', 'chapter': 'Chapter 9'},
    'Merge': {'phase': 2, 'actor': 'Simulated maintainer',
              'input': 'The approved fake PR.',
              'action': 'Perform a separate local simulated merge.',
              'output': 'MERGED in the local journal and fake service.',
              'gate': 'Approval must still match the current candidate and base.', 'chapter': 'Chapter 9'},
    'Release': {'phase': 2, 'actor': 'Simulated release operator',
                'input': 'The merged fake PR revision.',
                'action': 'Write a local release record.',
                'output': 'release.json with mode SIMULATED.',
                'gate': 'The fake service must confirm the same merged revision. Nothing is deployed.', 'chapter': 'Chapters 9, 14'},
}
STAGE_BLOCK = {'plan': 'Plan', 'build': 'Build / TDD', 'verify': 'Verify',
               'review': 'Review', 'publish': 'Open PR'}


@contextmanager
def controller(root):
    factory = Factory(Path(root), create=True)
    try:
        yield factory
    finally:
        factory.close()


def create_run(root, kind, scenario='happy', attempts=3):
    if scenario not in SCENARIOS:
        raise ValueError('Choose a supported learning scenario')
    with controller(root) as factory:
        return factory.create(f'{kind}-{uuid4().hex[:12]}', kind, scenario, attempts)


def list_runs(root):
    with controller(root) as factory:
        return sorted(factory.store.jobs(), key=lambda job: job['created_at'], reverse=True)


def next_action(job):
    stage = STAGES.get(job['state'])
    if stage:
        labels = {'plan': 'Run planning', 'build': 'Run build and TDD',
                  'verify': 'Run verification', 'review': 'Run simulated review',
                  'publish': 'Open simulated PR'}
        return 'step', labels[stage]
    return {'PR_OPEN': ('approve', 'Simulate approval'),
            'APPROVED': ('merge', 'Simulate merge'),
            'MERGED': ('release', 'Simulate release')}.get(job['state'])


def active_block(job):
    if job['state'] in STAGES:
        return STAGE_BLOCK[STAGES[job['state']]]
    return {'PR_OPEN': 'Approve', 'APPROVED': 'Merge',
            'MERGED': 'Release', 'RELEASED': 'Release'}.get(job['state'], 'Verify')


def perform(root, job_id, action):
    with controller(root) as factory:
        if action == 'step':
            return factory.step(job_id)
        if action == 'approve':
            return factory.approve(job_id, 'Reader (simulated)', simulate=True)
        if action == 'merge':
            return factory.merge(job_id, simulate=True)
        if action == 'release':
            return factory.release(job_id, simulate=True)
        raise ValueError('Unknown learning action')


def inspect_run(root, job_id):
    """Reading a checkpoint never executes tests or changes attempts."""
    with controller(root) as factory, factory.store.lock():
        job = factory.store.load(job_id)
        events = factory.store.events(job_id)
        records, candidate, current, code_diff = [], None, None, ''
        if job['candidate']:
            candidate = factory.candidate(job)
            current = lab.snapshot(candidate)['sha256']
            starter = (lab.CHECKPOINTS / 'starter.py' if job['kind'] == 'feature'
                       else Path(__file__).parent / 'bug' / 'checkpoints' / 'buggy.py')
            code_diff = ''.join(difflib.unified_diff(
                starter.read_text().splitlines(keepends=True),
                (candidate / 'kitchen' / 'booking.py').read_text().splitlines(keepends=True),
                fromfile='authored starter/booking.py', tofile='current candidate/booking.py'))
            for path in sorted((candidate / '.evidence').glob('????-run.json')):
                record = json.loads(path.read_text())
                record['output'] = path.with_name(path.name.replace('-run.json', '-output.txt')).read_text()
                records.append(record)
        plan_path = factory.store.root / 'jobs' / job_id / 'plan.json'
        plan = json.loads(plan_path.read_text()) if plan_path.is_file() else None
        plan_status = 'WAITING'
        if plan:
            plan_status = ('PASS' if hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
                           == job.get('plan_sha256') else 'STALE')
        verification = job.get('verification')
        fresh = bool(verification and current == verification['snapshot_sha256'])
        verified_states = {'VERIFIED', 'REVIEWED', 'PR_OPEN', 'APPROVED', 'MERGED', 'RELEASED'}
        verify_status = ('STALE' if verification and not fresh else
                         'PASS' if fresh and job['state'] in verified_states else
                         'REBUILD' if job['state'] == 'PLANNED' and candidate else 'WAITING')
        review = job.get('review')
        review_status = 'WAITING'
        if review:
            try:
                workers.validate_review(review, current)
                review_status = review['verdict'] if fresh else 'STALE'
            except ValueError:
                review_status = 'STALE'
        approval = job.get('approval')
        approval_status = 'WAITING'
        if approval:
            approval_status = ('PASS' if fresh and approval['source'] == current
                               and approval['base'] == job['base'] else 'STALE')
        gates = {
            'Plan': {'status': plan_status, 'detail': 'Accepted teaching ticket and current plan identity.'},
            'Verification': {'status': verify_status, 'detail': 'Required tests, matching RED and current candidate identity.'},
            'Review': {'status': review_status, 'detail': 'Current simulated review; no unresolved blocking findings.'},
            'Approval': {'status': approval_status, 'detail': 'Separate simulated decision on the current revision.'},
        }
        return {'job': job, 'events': events, 'records': records, 'plan': plan,
                'gates': gates, 'current_snapshot': current, 'code_diff': code_diff,
                'remote': factory.remote.get(job_id)}
