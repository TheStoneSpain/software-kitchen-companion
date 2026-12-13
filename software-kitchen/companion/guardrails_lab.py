"""Generated sequence checks and an isolated publication-guard mutation lab.

Standard-library only. Uses the real local controller, real lab tests and fake
workers/remote. Reopening connections models restart; it is not an OS crash test.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

import lab
from factory_core.engine import Factory, SimulatedCrash

SCENARIOS = ('happy', 'build_always_fail', 'stale_candidate', 'lost_ack',
             'build_fail_once', 'verify_fail_once', 'review_changes_once',
             'review_always_changes')


class Violation(AssertionError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def require(condition, code, message):
    if not condition:
        raise Violation(code, message)


def generate_cases(seed, cases):
    if type(seed) is not int or not 0 <= seed <= 2**32-1:
        raise ValueError('seed must be an integer from 0 through 4294967295')
    if type(cases) is not int or not 5 <= cases <= 40:
        raise ValueError('cases must be an integer from 5 through 40')
    rng = random.Random(seed)
    result = []
    for index in range(cases):
        scenario = SCENARIOS[index] if index < len(SCENARIOS) else rng.choice(SCENARIOS)
        budget = rng.randint(2, 3) if scenario == 'lost_ack' else rng.randint(1, 3)
        result.append({'id': f'case-{index}', 'scenario': scenario,
                       'kind': rng.choice(('feature', 'bug')), 'attempt_limit': budget,
                       'reopen_before': [True] + [rng.choice((False, True)) for _ in range(5*budget+5)]})
    return result


def observe(factory, before, after, limit):
    counts = after['attempts']
    require(after['max_attempts'] == limit, 'ATTEMPT_BUDGET', 'The accepted limit changed')
    require(all(before['attempts'][stage] <= count <= limit
                for stage, count in counts.items()), 'ATTEMPT_BUDGET',
            'A stage counter decreased or exceeded its persisted limit')
    events = factory.store.events(after['id'])
    starts = Counter(event['detail']['stage'] for event in events if event['kind'] == 'attempt_started')
    require(all(starts[stage] == count for stage, count in counts.items()),
            'ATTEMPT_JOURNAL', 'Counters disagree with committed attempt events')
    require(after['approval'] is None, 'AUTHORITY', 'Ordinary step granted approval')
    require(factory.remote.db.execute('SELECT count(*) FROM prs').fetchone()[0] <= 1,
            'DUPLICATE_PR', 'A single job created duplicate fake PRs')
    remote = factory.remote.get(after['id'])
    if remote:
        verification = after.get('verification') or {}
        review = after.get('review') or {}
        current = lab.snapshot(factory.candidate(after))['sha256']
        require(remote['source'] == verification.get('snapshot_sha256') == current
                and review.get('snapshot_sha256') == current
                and review.get('verdict') == 'PASS'
                and not any(f.get('blocking') and f.get('status') == 'OPEN'
                            for f in review.get('findings', [])),
                'PUBLICATION_EVIDENCE', 'A fake PR exists without current verification and passing review')


def run_checks(seed=13, cases=12):
    definitions = generate_cases(seed, cases)
    records = []
    for definition in definitions:
        trace = []
        with tempfile.TemporaryDirectory(prefix='kitchen-sequence-') as name:
            root = Path(name) / 'factory'
            factory = Factory(root, create=True)
            special = definition['scenario']
            scenario = 'happy' if special in ('stale_candidate', 'lost_ack') else special
            job_id = definition['id']
            factory.create(job_id, definition['kind'], scenario, definition['attempt_limit'])
            edited = crashed = False
            original_pr = None
            try:
                for reopen in definition['reopen_before']:
                    before = factory.store.load(job_id)
                    if reopen or (crashed and before['pending']):
                        old_events = factory.store.events(job_id)
                        old_remote = factory.remote.get(job_id)
                        factory.close()
                        factory = Factory(root)
                        require(factory.store.load(job_id) == before
                                and factory.store.events(job_id) == old_events
                                and factory.remote.get(job_id) == old_remote,
                                'RESTART_PERSISTENCE', 'Reopen changed persisted observations')
                        trace.append({'action': 'reopen', 'state': before['state']})
                    if before['state'] == 'REVIEWED' and special == 'stale_candidate' and not edited:
                        path = factory.candidate(before) / 'kitchen/booking.py'
                        path.write_text(path.read_text() + '\n# changed after verification and review\n')
                        edited = True
                        trace.append({'action': 'edit_after_review'})
                    crash = before['state'] == 'REVIEWED' and special == 'lost_ack' and not crashed
                    try:
                        factory.step(job_id, crash_after_publish=crash)
                    except SimulatedCrash:
                        crashed = True
                        original_pr = factory.remote.get(job_id)['number']
                        trace.append({'action': 'lost_ack', 'pr': original_pr})
                    after = factory.store.load(job_id)
                    trace.append({'action': 'step', 'state': after['state'], 'attempts': after['attempts']})
                    observe(factory, before, after, definition['attempt_limit'])
                    if after['state'] in ('PR_OPEN', 'BLOCKED'):
                        again = factory.step(job_id)
                        require(again == after, 'TERMINAL_RESUME', 'Resume repeated terminal work')
                        if original_pr is not None and after['state'] == 'PR_OPEN':
                            require(after['pr'] == original_pr, 'DUPLICATE_PR', 'Recovery changed PR identity')
                        break
                else:
                    raise Violation('RUN_BOUND', 'Generated sequence did not reach a stopping state')
            except Violation as exc:
                return {'result': 'FAIL', 'seed': seed, 'cases': cases,
                        'counterexample': {'code': exc.code, 'message': str(exc),
                                           'case': definition, 'trace': trace}}
            finally:
                factory.close()
            records.append({'case': definition, 'state': after['state'],
                            'attempts': after['attempts'], 'trace': trace})
    return {'result': 'PASS', 'seed': seed, 'cases': cases, 'records': records,
            'scope': 'Bounded generated sequences; reopened SQLite connections; fake workers and remote; real product tests'}


def demo(seed=13, cases=12):
    generate_cases(seed, cases)
    source = Path(__file__).resolve().parent
    engine = source / 'factory_core/engine.py'
    original = engine.read_bytes()
    old = "elif stage == 'publish':\n            source = self.assert_current(job)"
    new = "elif stage == 'publish':\n            source = job['verification']['snapshot_sha256']"
    with tempfile.TemporaryDirectory(prefix='kitchen-mutation-') as name:
        copy = Path(name) / 'companion'
        shutil.copytree(source, copy, ignore=shutil.ignore_patterns('.runs', '.factory', '__pycache__'))
        target = copy / 'factory_core/engine.py'
        text = target.read_text()
        require(text.count(old) == 1, 'MUTATION_SETUP', 'Expected publication guard was not found exactly once')
        command = [sys.executable, '-B', 'guardrails_lab.py', 'check', '--seed', str(seed), '--cases', str(cases)]

        def replay():
            run = subprocess.run(command, cwd=copy, capture_output=True, text=True, timeout=180)
            if run.returncode not in (0, 1):
                raise RuntimeError(f'Check failed outside its assertion contract: {run.stderr}')
            return run.returncode, json.loads(run.stdout)

        baseline_code, baseline = replay()
        require(baseline_code == 0 and baseline['result'] == 'PASS', 'BASELINE', 'Unmodified controller failed')
        target.write_text(text.replace(old, new))
        red_code, red = replay()
        target.write_bytes(original)
        green_code, green = replay()
        require(green_code == 0 and green['result'] == 'PASS', 'RESTORED', 'Restored controller failed')
        killed = red_code == 1 and red.get('counterexample', {}).get('code') == 'PUBLICATION_EVIDENCE'
        require(engine.read_bytes() == original, 'SOURCE_CHANGED', 'The source controller changed')
    return {'result': 'PASS' if killed else 'MUTANT_SURVIVED', 'seed': seed, 'cases': cases,
            'baseline': baseline['result'], 'mutant': 'KILLED' if killed else 'SURVIVED',
            'mutation': 'Skip publication freshness check in a temporary copy',
            'counterexample': red.get('counterexample'), 'restored': green['result'],
            'source_sha256': hashlib.sha256(original).hexdigest(), 'source_unchanged': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check', 'demo'))
    parser.add_argument('--seed', type=int, default=13)
    parser.add_argument('--cases', type=int, default=12)
    parser.add_argument('--report', type=Path, help='Save the full report; refuse an existing file')
    args = parser.parse_args()
    try:
        generate_cases(args.seed, args.cases)
        if args.report and args.report.exists():
            raise ValueError('Report already exists; choose a fresh report filename')
        result = (demo if args.command == 'demo' else run_checks)(args.seed, args.cases)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            with args.report.open('x') as handle:
                json.dump(result, handle, indent=2)
                handle.write('\n')
        print(json.dumps(result, indent=2))
        return 0 if result['result'] == 'PASS' else 1
    except (ValueError, OSError, RuntimeError, Violation, subprocess.TimeoutExpired) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
