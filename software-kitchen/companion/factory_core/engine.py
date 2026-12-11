"""Persist intent before a stage, validate evidence, then commit the transition."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import lab
from . import workers
from .remote import FakeRemote
from .store import Store, identifier, now

STAGES = {'NEW': 'plan', 'PLANNED': 'build', 'BUILT': 'verify',
          'VERIFIED': 'review', 'REVIEWED': 'publish'}
TERMINAL_RUN = {'PR_OPEN', 'APPROVED', 'MERGED', 'RELEASED', 'BLOCKED'}


class SimulatedCrash(RuntimeError):
    pass


class Factory:
    def __init__(self, root, create=False):
        self.store = Store(root, create=create)
        self.remote = FakeRemote(self.store.root)

    def close(self):
        self.remote.close()
        self.store.close()

    def create(self, job_id, kind, scenario='happy', attempts=3):
        identifier(job_id)
        if kind not in ('feature', 'bug') or scenario not in workers.SCENARIOS:
            raise ValueError('Unknown job kind or scenario')
        if type(attempts) is not int or not 1 <= attempts <= 10:
            raise ValueError('Attempt limit must be an integer from 1 through 10')
        with self.store.lock():
            job = {'id': job_id, 'kind': kind, 'scenario': scenario, 'state': 'NEW',
                   'mode': 'SIMULATED', 'max_attempts': attempts,
                   'attempts': {stage: 0 for stage in STAGES.values()},
                   'pending': None, 'candidate': None, 'verification': None,
                   'review': None, 'pr': None, 'approval': None, 'base': 'teaching-base-v1',
                   'created_at': now(), 'updated_at': now(), 'reason': None}
            self.store.create(job)
            return job

    def candidate(self, job):
        relative = job.get('candidate')
        if not relative:
            raise ValueError('No candidate workspace')
        path = (self.store.root / relative).resolve()
        if not path.is_relative_to(self.store.root):
            raise ValueError('Candidate escaped the factory root')
        return lab.workspace(path)

    def assert_current(self, job):
        candidate = self.candidate(job)
        expected = job.get('verification')
        if not expected or lab.snapshot(candidate)['sha256'] != expected.get('snapshot_sha256'):
            raise ValueError('Verification is stale; recheck the candidate before advancing')
        if job.get('review'):
            workers.validate_review(job['review'], expected['snapshot_sha256'])
            if job['review']['verdict'] != 'PASS':
                raise ValueError('Required review has not passed')
        return expected['snapshot_sha256']

    def step(self, job_id, crash_after_publish=False):
        with self.store.lock():
            job = self.store.load(job_id)
            if job['state'] in TERMINAL_RUN:
                return job
            if job['state'] not in STAGES:
                raise ValueError('Invalid persisted state')
            stage = STAGES[job['state']]
            if job['attempts'][stage] >= job['max_attempts']:
                job.update(state='BLOCKED', pending=None, reason=f'{stage} attempt budget exhausted')
                self.store.save(job, 'blocked', {'stage': stage, 'reason': job['reason']})
                return job
            job['attempts'][stage] += 1
            attempt = job['attempts'][stage]
            prior_pending = job['pending']
            job['pending'] = {'stage': stage, 'attempt': attempt}
            self.store.save(job, 'attempt_started', {'stage': stage, 'attempt': attempt,
                                                   'interrupted_previous': prior_pending})
            try:
                self._execute(job, stage, attempt, crash_after_publish)
            except SimulatedCrash:
                # Intentionally leave the committed pending intent and consumed attempt.
                raise
            except (ValueError, RuntimeError, OSError, KeyError, TypeError) as exc:
                job['reason'] = str(exc)
                job['pending'] = None
                if job['attempts'][stage] >= job['max_attempts'] or isinstance(exc, ValueError):
                    job['state'] = 'BLOCKED'
                self.store.save(job, 'blocked' if job['state'] == 'BLOCKED' else 'attempt_failed',
                                {'stage': stage, 'attempt': attempt, 'reason': str(exc)})
                return job
            job['pending'] = None
            self.store.save(job, 'stage_completed', {'stage': stage, 'attempt': attempt, 'state': job['state']})
            return job

    def _execute(self, job, stage, attempt, crash_after_publish):
        root = self.store.root
        if stage == 'plan':
            plan = workers.validate_plan(workers.plan(job['kind'], job['scenario']), job['kind'])
            folder = root / 'jobs' / job['id']
            folder.mkdir(parents=True, exist_ok=True)
            lab.write_json(folder / 'plan.json', plan)
            job['plan_sha256'] = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
            job['state'] = 'PLANNED'
        elif stage == 'build':
            plan = json.loads((root / 'jobs' / job['id'] / 'plan.json').read_text())
            workers.validate_plan(plan, job['kind'])
            if hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest() != job['plan_sha256']:
                raise ValueError('Plan changed after validation')
            destination = root / 'jobs' / job['id'] / f'attempt-{attempt}'
            candidate = workers.build(job['kind'], job['scenario'], attempt, destination)
            job.update(candidate=str(candidate.relative_to(root)), verification=None, review=None,
                       approval=None, reason=None, state='BUILT')
        elif stage == 'verify':
            candidate = self.candidate(job)
            if json.loads((candidate / 'ticket.json').read_text()) != workers.ticket(job['kind']):
                raise ValueError('Candidate ticket differs from the accepted plan')
            job['verification'] = workers.verify(job['kind'], candidate, job['scenario'], attempt)
            job.update(state='VERIFIED', reason=None)
        elif stage == 'review':
            source = self.assert_current(job)
            review = workers.validate_review(workers.review(source, job['scenario'], attempt), source)
            if review['verdict'] == 'CHANGES':
                job.update(review=review, approval=None, reason='Simulated reviewer requested changes')
                if attempt >= job['max_attempts'] or job['attempts']['build'] >= job['max_attempts']:
                    job['state'] = 'BLOCKED'
                else:
                    job['state'] = 'PLANNED'
                self.store.save(job, 'review_changes', {'attempt': attempt, 'next_state': job['state']})
            else:
                job.update(review=review, state='REVIEWED', reason=None)
        elif stage == 'publish':
            source = self.assert_current(job)
            if not job['review'] or job['review']['verdict'] != 'PASS':
                raise ValueError('Publication needs a passing current review')
            pr = self.remote.ensure_pr(job['id'], source, job['base'])
            if crash_after_publish:
                raise SimulatedCrash('Fake remote accepted the PR; local acknowledgement was lost')
            job.update(pr=pr['number'], state='PR_OPEN', reason=None)

    def run(self, job_id, steps=100, crash_after_publish=False):
        if type(steps) is not int or not 1 <= steps <= 100:
            raise ValueError('steps must be from 1 through 100')
        for _ in range(steps):
            job = self.step(job_id, crash_after_publish)
            if job['state'] in TERMINAL_RUN:
                return job
        return self.store.load(job_id)

    def recheck(self, job_id):
        with self.store.lock():
            job = self.store.load(job_id)
            if job['state'] not in {'BUILT', 'VERIFIED', 'REVIEWED', 'PR_OPEN', 'APPROVED', 'BLOCKED'} or not job['candidate']:
                raise ValueError('Only an existing unmerged candidate can be rechecked')
            job.update(state='BUILT', verification=None, review=None, approval=None, pending=None, reason=None)
            self.store.save(job, 'recheck_requested', {'budgets_preserved': True})
            return job

    def approve(self, job_id, actor, simulate=False):
        if not simulate:
            raise ValueError('This is a local simulator; pass --simulate explicitly')
        with self.store.lock():
            job = self.store.load(job_id)
            if job['state'] != 'PR_OPEN':
                raise ValueError('Approval requires PR_OPEN')
            source = self.assert_current(job)
            if not job['review']:
                raise ValueError('Approval requires review evidence')
            self.remote.approve(job_id, source, job['base'], actor)
            job.update(state='APPROVED', approval={'actor': actor, 'source': source, 'base': job['base'], 'mode': 'SIMULATED'})
            self.store.save(job, 'approved_simulated', job['approval'])
            return job

    def merge(self, job_id, simulate=False):
        if not simulate:
            raise ValueError('This is a local simulator; pass --simulate explicitly')
        with self.store.lock():
            job = self.store.load(job_id)
            if job['state'] != 'APPROVED':
                raise ValueError('Merge requires APPROVED')
            source = self.assert_current(job)
            if job['approval']['source'] != source or job['approval']['base'] != job['base']:
                raise ValueError('Approval is stale')
            self.remote.merge(job_id, source, job['base'])
            job['state'] = 'MERGED'
            self.store.save(job, 'merged_simulated', {'pr': job['pr'], 'source': source})
            return job

    def release(self, job_id, simulate=False):
        if not simulate:
            raise ValueError('This is a local simulator; pass --simulate explicitly')
        with self.store.lock():
            job = self.store.load(job_id)
            if job['state'] != 'MERGED':
                raise ValueError('Release requires MERGED')
            source = self.assert_current(job)
            remote = self.remote.get(job_id)
            if not remote or remote['status'] != 'MERGED' or remote['source'] != source:
                raise ValueError('Release needs the merged fake PR revision')
            artifact = {'job': job_id, 'source': source, 'mode': 'SIMULATED', 'status': 'RELEASED'}
            lab.write_json(self.store.root / 'jobs' / job_id / 'release.json', artifact)
            job['state'] = 'RELEASED'
            self.store.save(job, 'released_simulated', artifact)
            return job

    def metrics(self):
        jobs = self.store.jobs()
        states = {}
        for job in jobs:
            states[job['state']] = states.get(job['state'], 0) + 1
        durations = [(datetime.fromisoformat(j['updated_at'])-datetime.fromisoformat(j['created_at'])).total_seconds() for j in jobs]
        return {'mode': 'SIMULATED', 'jobs': len(jobs), 'states': states,
                'stage_attempts': sum(sum(j['attempts'].values()) for j in jobs),
                'mean_observed_job_seconds': sum(durations)/len(durations) if durations else None,
                'metric_scope': 'Local exercise cycle times and outcomes; not production DORA metrics'}
