#!/usr/bin/env python3
"""Offline teaching lab. Local evidence is inspectable, not tamper-proof."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / 'fixtures'
CHECKPOINTS = ROOT / 'checkpoints'
EXISTING = {
    'test_existing.ExistingBehavior.test_available_seat_is_confirmed',
    'test_existing.ExistingBehavior.test_guest_names_are_trimmed',
    'test_existing.ExistingBehavior.test_blank_guest_is_rejected',
    'test_existing.ExistingBehavior.test_invalid_capacity_is_rejected',
}
FEATURE = {row['tests'][0] for row in json.loads(
    (FIXTURES / 'ticket.json').read_text())['acceptance_criteria']}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')


def workspace(path):
    path = Path(path).resolve()
    require((path / '.kitchen-lab').is_file(), 'Not a kitchen lab workspace')
    require(not any(p.is_symlink() for p in path.rglob('*')), 'Symlinks are not supported')
    return path


def init(path):
    path = Path(path).resolve()
    require(not path.exists(), 'Workspace already exists; choose a new directory')
    path.mkdir(parents=True)
    (path / '.kitchen-lab').write_text('software-kitchen-pilot-v1\n')
    (path / 'kitchen').mkdir()
    (path / 'tests').mkdir()
    (path / '.evidence').mkdir()
    (path / 'kitchen' / '__init__.py').write_text('')
    shutil.copyfile(CHECKPOINTS / 'starter.py', path / 'kitchen' / 'booking.py')
    for source, target in [('app.py', 'kitchen/app.py'),
                           ('test_existing.py', 'tests/test_existing.py'),
                           ('run_suite.py', 'run_suite.py'), ('ticket.json', 'ticket.json')]:
        shutil.copyfile(FIXTURES / source, path / target)
    return path


def add_tests(path):
    path = workspace(path)
    target = path / 'tests' / 'test_waitlist.py'
    require(not target.exists(), 'Feature tests already exist; refusing to overwrite')
    shutil.copyfile(FIXTURES / 'test_waitlist.py', target)


def apply(path, checkpoint):
    path = workspace(path)
    predecessor = {'green': 'starter', 'refactor': 'green'}[checkpoint]
    target = path / 'kitchen' / 'booking.py'
    require(target.read_bytes() == (CHECKPOINTS / f'{predecessor}.py').read_bytes(),
            'Booking code differs from the expected checkpoint; preserving your edits')
    shutil.copyfile(CHECKPOINTS / f'{checkpoint}.py', target)


def snapshot(path):
    files = sorted([*path.glob('kitchen/**/*.py'), *path.glob('tests/**/*.py'),
                    path / 'ticket.json', path / 'run_suite.py'])
    manifest = {str(p.relative_to(path)): digest(p.read_bytes()) for p in files}
    def group(prefix):
        return digest(json.dumps({k: v for k, v in manifest.items() if k.startswith(prefix)},
                                 sort_keys=True).encode())
    return {'sha256': digest(json.dumps(manifest, sort_keys=True).encode()),
            'tests_sha256': group('tests/'), 'code_sha256': group('kitchen/'),
            'ticket_sha256': manifest['ticket.json'], 'files': manifest}


def clean_pass(record):
    result = record.get('result', {})
    return (record.get('state') == 'PASS' and record.get('exit_code') == 0
            and result.get('tests_run', 0) > 0
            and not any(result.get(key) for key in (
                'failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes')))


def run_tests(path, label='test'):
    path = workspace(path)
    require((path / 'run_suite.py').read_bytes() == (FIXTURES / 'run_suite.py').read_bytes(),
            'Restore the supplied test recorder before running this lab')
    before = snapshot(path)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env.pop('PYTHONPATH', None)
    env.pop('PYTHONHOME', None)
    with tempfile.TemporaryDirectory(prefix='kitchen-result-') as tmp:
        result_file = Path(tmp) / 'result.json'
        command = [sys.executable, 'run_suite.py', str(result_file)]
        try:
            proc = subprocess.run(command, cwd=path, env=env, text=True,
                                  capture_output=True, timeout=30)
            log, code = proc.stdout + proc.stderr, proc.returncode
            result = json.loads(result_file.read_text()) if result_file.exists() else {}
        except subprocess.TimeoutExpired as exc:
            log, code, result = f'Test run timed out: {exc}', 124, {}
    after = snapshot(path)
    state = 'FAIL'
    if before != after or not result or result.get('errors') or code not in (0, 1):
        state = 'ERROR'
    elif not result['tests_run'] or any(result[k] for k in (
            'skipped', 'expected_failures', 'unexpected_successes')):
        state = 'INCOMPLETE'
    elif code == 0 and not result['failures']:
        state = 'PASS'
    record = {'schema': 1, 'label': label, 'state': state,
              'recorded_at': datetime.now(timezone.utc).isoformat(),
              'python': sys.version.split()[0], 'command': 'python run_suite.py <result.json>',
              'exit_code': code, 'snapshot': before, 'unchanged_during_run': before == after,
              'result': result}
    evidence = path / '.evidence'
    numbers = [int(p.stem.split('-')[0]) for p in evidence.glob('[0-9][0-9][0-9][0-9]-run.json')]
    index = max(numbers, default=0) + 1
    require(index <= 9999, 'Run limit reached; start a new lab')
    stem = f'{index:04d}'
    write_json(evidence / f'{stem}-run.json', record)
    (evidence / f'{stem}-output.txt').write_text(log)
    print(f'{label}: {state} ({result.get("tests_run", 0)} tests; '
          f'{len(result.get("failures", []))} failures; {len(result.get("errors", []))} errors)')
    return record


def packet(path):
    path = workspace(path)
    records = [json.loads(p.read_text()) for p in sorted((path / '.evidence').glob('????-run.json'))]
    require(records, 'No test evidence')
    latest = records[-1]
    require(clean_pass(latest), 'Latest run must pass with no missing, skipped or errored tests')
    require(latest['snapshot'] == snapshot(path), 'Evidence is stale; rerun the tests')
    require(set(latest['result']['test_ids']) >= EXISTING | FEATURE,
            'Required baseline or acceptance tests are missing')
    rows = json.loads((path / 'ticket.json').read_text())['acceptance_criteria']
    ids = [row['id'] for row in rows]
    require(len(ids) == len(set(ids)) and set(ids) == {'AC1', 'AC2', 'AC3', 'AC4'},
            'Acceptance criteria must be unique and complete: AC1 through AC4')
    expected_rows = json.loads((FIXTURES / 'ticket.json').read_text())['acceptance_criteria']
    require({r['id']: r['tests'] for r in rows} == {r['id']: r['tests'] for r in expected_rows},
            'Acceptance-to-test mapping differs from this pilot ticket')
    red_index = None
    for index, record in enumerate(records[:-1]):
        result = record['result']
        if (record['state'] == 'FAIL' and record['exit_code'] == 1
                and record['unchanged_during_run']
                and set(result.get('failures', [])) == FEATURE
                and set(result.get('test_ids', [])) == EXISTING | FEATURE
                and not any(result.get(k) for k in ('errors', 'skipped', 'expected_failures', 'unexpected_successes'))
                and record['snapshot']['tests_sha256'] == latest['snapshot']['tests_sha256']
                and record['snapshot']['ticket_sha256'] == latest['snapshot']['ticket_sha256']):
            red_index = index
            break
    require(red_index is not None, 'Missing the expected RED run for these tests and ticket')
    red = records[red_index]
    require(any(clean_pass(r) and set(r['result']['test_ids']) == EXISTING
                and r['snapshot']['code_sha256'] == red['snapshot']['code_sha256']
                for r in records[:red_index]), 'Missing a passing baseline before RED')
    payload = {'state': 'READY_FOR_HUMAN_REVIEW', 'ticket': 'WK-001',
               'snapshot_sha256': latest['snapshot']['sha256'],
               'tests_run': latest['result']['tests_run'],
               'acceptance_criteria': rows,
               'approval': 'NOT_REQUESTED', 'pr': 'NOT_CREATED', 'merge': 'NOT_PERFORMED',
               'limitation': 'Local editable records; no authenticated CI or independent review'}
    write_json(path / '.evidence' / 'review-packet.json', payload)
    (path / '.evidence' / 'pr-body.md').write_text(
        '# Waitlist guests when a service is full\n\n'
        'A full service previously returned FULL. It now queues guests in arrival order, '
        'returns WAITLISTED and a one-based position, and preserves confirmed capacity.\n\n'
        f'Validation: baseline 4 passed; expected RED 4 failed; current {payload["tests_run"]} passed.\n\n'
        f'Source snapshot: `{payload["snapshot_sha256"]}`\n\n'
        'Scope excludes persistence, cancellation, promotion, concurrency and identity deduplication.\n\n'
        '- [ ] Reviewer checks behavior, tests, entry point and scope.\n'
        '- [ ] Trusted CI passes for the current PR head.\n'
        '- [ ] Required approval applies to the current PR head.\n'
        '- [ ] Authorized maintainer checks merge eligibility.\n')
    print('READY_FOR_HUMAN_REVIEW — local packet only; no PR, approval or merge')
    return payload


def demo(path):
    path = init(path)
    require(clean_pass(run_tests(path, 'baseline')), 'Baseline did not pass')
    add_tests(path)
    red = run_tests(path, 'red')
    require(red['state'] == 'FAIL' and set(red['result']['failures']) == FEATURE,
            'RED did not fail for the intended acceptance assertions')
    apply(path, 'green')
    require(clean_pass(run_tests(path, 'green')), 'GREEN did not pass')
    apply(path, 'refactor')
    require(clean_pass(run_tests(path, 'refactor')), 'Refactor did not pass')
    return packet(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('init', 'add-tests', 'test', 'apply', 'packet', 'demo'):
        child = sub.add_parser(name)
        child.add_argument('--workspace', type=Path, required=True)
        if name == 'apply':
            child.add_argument('--checkpoint', choices=['green', 'refactor'], required=True)
        if name == 'test':
            child.add_argument('--label', default='test')
    args = parser.parse_args()
    try:
        if args.command == 'apply':
            apply(args.workspace, args.checkpoint)
        elif args.command == 'test':
            record = run_tests(args.workspace, args.label)
            return 0 if clean_pass(record) else (1 if record['state'] == 'FAIL' else 2)
        else:
            {'init': init, 'add-tests': add_tests, 'packet': packet, 'demo': demo}[args.command](args.workspace)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f'BLOCKED: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    if sys.version_info < (3, 11):
        raise SystemExit('This pilot supports Python 3.11 or newer')
    raise SystemExit(main())
