#!/usr/bin/env python3
"""Chapter 5: reproduce a queue defect, fix it, and exercise local review gates."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import lab

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / 'bug' / 'fixtures'
CHECKPOINTS = ROOT / 'bug' / 'checkpoints'
PROMOTION_TESTS = {
    'test_promotion_existing.PromotionExisting.' + name for name in (
        'test_cancel_releases_one_confirmed_seat',
        'test_unknown_cancellation_leaves_state_unchanged',
        'test_full_service_does_not_promote',
        'test_empty_waitlist_does_not_promote',
        'test_first_promotion_confirms_oldest_waiter',
        'test_public_command_rejects_unknown_action',
    )
}
BASELINE = lab.EXISTING | lab.FEATURE | PROMOTION_TESTS
EXPECTED_ROWS = json.loads((FIXTURES / 'ticket.json').read_text())['acceptance_criteria']
REGRESSIONS = {row['tests'][0] for row in EXPECTED_ROWS}
REVIEW_CHECKS = {'ticket', 'reproduction', 'root_cause', 'diff', 'regressions', 'public_entry', 'scope'}


def workspace(path):
    path = lab.workspace(path)
    lab.require((path / '.kitchen-bug-lab').is_file(), 'Use a Chapter 5 bug workspace')
    return path


def init(path):
    path = lab.init(path)
    (path / '.kitchen-bug-lab').write_text('software-kitchen-ch05-v1\n')
    shutil.copyfile(CHECKPOINTS / 'buggy.py', path / 'kitchen' / 'booking.py')
    shutil.copyfile(lab.FIXTURES / 'test_waitlist.py', path / 'tests' / 'test_waitlist.py')
    for source, target in [('app.py', 'kitchen/app.py'), ('ticket.json', 'ticket.json'),
                           ('scenario.json', 'scenario.json'),
                           ('test_promotion_existing.py', 'tests/test_promotion_existing.py')]:
        shutil.copyfile(FIXTURES / source, path / target)
    return path


def add_regression(path):
    path = workspace(path)
    target = path / 'tests' / 'test_promotion_regression.py'
    lab.require(not target.exists(), 'Regression tests exist; refusing to overwrite')
    shutil.copyfile(FIXTURES / 'test_promotion_regression.py', target)


def apply_fix(path):
    path = workspace(path)
    target = path / 'kitchen' / 'booking.py'
    lab.require(target.read_bytes() == (CHECKPOINTS / 'buggy.py').read_bytes(),
                'Booking code differs from the buggy checkpoint; preserving your edits')
    shutil.copyfile(CHECKPOINTS / 'fixed.py', target)


def validate_packet(path):
    path = workspace(path)
    records = [json.loads(p.read_text()) for p in sorted((path / '.evidence').glob('????-run.json'))]
    lab.require(records, 'No test evidence')
    latest = records[-1]
    lab.require(lab.clean_pass(latest), 'Latest run must pass without skipped or errored tests')
    lab.require(latest['snapshot'] == lab.snapshot(path), 'Evidence is stale; rerun the tests')
    lab.require(set(latest['result']['test_ids']) >= BASELINE | REGRESSIONS,
                'Required baseline or regression tests are missing')
    ticket = json.loads((path / 'ticket.json').read_text())
    lab.require(ticket['id'] == 'WK-002', 'Wrong bug ticket')
    rows = ticket['acceptance_criteria']
    ids = [row['id'] for row in rows]
    lab.require(len(ids) == len(set(ids)) and set(ids) == {'B1', 'B2', 'B3', 'B4'},
                'Bug behavior IDs must be unique and complete: B1 through B4')
    lab.require({r['id']: r['tests'] for r in rows} == {r['id']: r['tests'] for r in EXPECTED_ROWS},
                'Bug behavior-to-test mapping differs from this lesson')
    matched = False
    for index, record in enumerate(records[:-1]):
        result = record['result']
        if (record['state'] == 'FAIL' and record['exit_code'] == 1
                and record['unchanged_during_run']
                and set(result.get('failures', [])) == REGRESSIONS
                and set(result.get('test_ids', [])) == BASELINE | REGRESSIONS
                and not any(result.get(key) for key in ('errors', 'skipped', 'expected_failures', 'unexpected_successes'))
                and record['snapshot']['tests_sha256'] == latest['snapshot']['tests_sha256']
                and record['snapshot']['ticket_sha256'] == latest['snapshot']['ticket_sha256']
                and any(lab.clean_pass(before) and set(before['result']['test_ids']) == BASELINE
                        and before['snapshot']['code_sha256'] == record['snapshot']['code_sha256']
                        for before in records[:index])):
            matched = True
            break
    lab.require(matched, 'Missing the matching RED regression and earlier passing baseline')
    return {'state': 'READY_FOR_HUMAN_REVIEW', 'ticket': 'WK-002',
            'snapshot_sha256': latest['snapshot']['sha256'],
            'tests_run': latest['result']['tests_run'], 'acceptance_criteria': rows,
            'approval': 'NOT_GRANTED', 'pr': 'NOT_CREATED', 'merge': 'NOT_PERFORMED',
            'limitation': 'Editable local records; no authenticated identity, CI or approval'}


def packet(path):
    path = workspace(path)
    result = validate_packet(path)
    lab.write_json(path / '.evidence' / 'review-packet.json', result)
    (path / '.evidence' / 'pr-body.md').write_text(
        '# Consume the waiting queue when promoting a guest\n\n'
        'With two seats available, repeated promotions previously confirmed Ben twice. '
        'They now confirm Ben then Cleo and empty the queue.\n\n'
        'Cause: promotion read waiting[0] without removing the guest. '
        'The fix uses pop(0); capacity checks and the public API are unchanged.\n\n'
        f'Validation: baseline 14 passed; RED 4 assertion failures; current {result["tests_run"]} passed.\n\n'
        f'Source snapshot: `{result["snapshot_sha256"]}`\n\n'
        'Scope: sequential in-memory calls. No retry deduplication, persistence or concurrency guarantee.\n\n'
        '- [ ] Independent reviewer assesses reproduction, cause, diff and tests.\n'
        '- [ ] All blocking findings resolved on this revision.\n'
        '- [ ] Trusted CI and authorized approval required before merge.\n')
    print('READY_FOR_HUMAN_REVIEW — local packet; approval NOT_GRANTED')
    return result


def review_template(path):
    path = workspace(path)
    packet = validate_packet(path)
    target = path / '.evidence' / 'review.json'
    lab.require(not target.exists(), 'Review exists; preserve it and use a new review filename')
    review = {'schema': 1, 'ticket': 'WK-002', 'snapshot_sha256': packet['snapshot_sha256'],
              'reviewer': 'PENDING', 'mode': 'MANUAL', 'disposition': 'PENDING',
              'checks': {key: False for key in sorted(REVIEW_CHECKS)}, 'findings': []}
    lab.write_json(target, review)
    print('Wrote .evidence/review.json; a reviewer must supply judgments')
    return review


def validate_review(packet, review):
    lab.require(isinstance(review, dict) and type(review.get('schema')) is int
                and review['schema'] == 1, 'Invalid review schema')
    lab.require(review.get('ticket') == 'WK-002', 'Review is for a different ticket')
    lab.require(review.get('snapshot_sha256') == packet['snapshot_sha256'],
                'Review is stale; review the current snapshot')
    lab.require(isinstance(review.get('reviewer'), str)
                and review['reviewer'].strip() not in ('', 'PENDING'), 'Reviewer name is required')
    lab.require(review.get('mode') in ('MANUAL', 'SIMULATED'), 'Review mode must be explicit')
    lab.require(review.get('disposition') == 'PASS', 'Reviewer has not passed this revision')
    checks = review.get('checks')
    lab.require(isinstance(checks, dict) and set(checks) == REVIEW_CHECKS
                and all(value is True for value in checks.values()), 'Required review checks are incomplete')
    findings = review.get('findings')
    lab.require(isinstance(findings, list), 'Review findings must be a list')
    seen = set()
    for finding in findings:
        lab.require(isinstance(finding, dict), 'Invalid review finding')
        finding_id = finding.get('id')
        lab.require(isinstance(finding_id, str) and finding_id.strip() and finding_id not in seen,
                    'Finding IDs must be nonempty and unique')
        seen.add(finding_id)
        lab.require(type(finding.get('blocking')) is bool
                    and finding.get('status') in ('OPEN', 'RESOLVED')
                    and isinstance(finding.get('note'), str) and finding['note'].strip(),
                    'Finding needs blocking, status and a note')
        lab.require(not (finding['blocking'] and finding['status'] == 'OPEN'),
                    f'Unresolved blocking finding: {finding_id}')


def gate(path, review_path):
    path = workspace(path)
    output = path / '.evidence' / 'review-gate.json'
    try:
        packet = validate_packet(path)
        review = json.loads(Path(review_path).read_text())
        validate_review(packet, review)
        result = {'state': 'REVIEW_EVIDENCE_COMPLETE', 'ticket': 'WK-002',
                  'snapshot_sha256': packet['snapshot_sha256'],
                  'review_sha256': lab.digest(Path(review_path).read_bytes()),
                  'reviewer': review['reviewer'], 'review_mode': review['mode'],
                  'approval': 'NOT_GRANTED', 'pr': 'NOT_CREATED', 'merge': 'NOT_PERFORMED',
                  'limitation': 'Local schema and freshness check, not authenticated independent approval'}
    except (ValueError, KeyError, TypeError, OSError) as exc:
        lab.write_json(output, {'state': 'BLOCKED', 'reason': str(exc), 'approval': 'NOT_GRANTED'})
        raise ValueError(str(exc)) from exc
    lab.write_json(output, result)
    print(f'REVIEW_EVIDENCE_COMPLETE ({review["mode"]}) — approval NOT_GRANTED')
    return result


def simulated_review(packet, blocker):
    """Authored gate-test input, never a real review decision."""
    return {'schema': 1, 'ticket': 'WK-002', 'snapshot_sha256': packet['snapshot_sha256'],
            'reviewer': 'training-fixture', 'mode': 'SIMULATED', 'disposition': 'PASS',
            'checks': {key: True for key in sorted(REVIEW_CHECKS)},
            'findings': [{'id': 'R1', 'blocking': True, 'status': 'OPEN' if blocker else 'RESOLVED',
                          'note': 'Training-only finding used to exercise the blocking gate.'}]}


def demo(path):
    path = init(path)
    lab.require(lab.clean_pass(lab.run_tests(path, 'bug-baseline')), 'Baseline did not pass')
    add_regression(path)
    red = lab.run_tests(path, 'bug-red')
    lab.require(red['state'] == 'FAIL' and set(red['result']['failures']) == REGRESSIONS,
                'RED did not reproduce the intended defect')
    apply_fix(path)
    lab.require(lab.clean_pass(lab.run_tests(path, 'bug-green')), 'Fix did not pass')
    result = packet(path)
    review_template(path)
    for blocker, filename in [(True, 'simulated-review-blocked.json'), (False, 'simulated-review-pass.json')]:
        target = path / '.evidence' / filename
        lab.write_json(target, simulated_review(result, blocker))
        if blocker:
            try:
                gate(path, target)
            except ValueError as exc:
                lab.require('Unresolved blocking finding' in str(exc), 'Unexpected gate failure')
                print(f'EXPECTED BLOCK: {exc}')
            else:
                raise ValueError('Gate incorrectly accepted an unresolved blocker')
        else:
            gate(path, target)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('init', 'add-regression', 'test', 'apply-fix', 'packet', 'review-template', 'gate', 'demo'):
        child = sub.add_parser(name)
        child.add_argument('--workspace', required=True, type=Path)
        if name == 'test':
            child.add_argument('--label', default='test')
        if name == 'gate':
            child.add_argument('--review', required=True, type=Path,
                               help='Review filename relative to the shell working directory')
    args = parser.parse_args()
    try:
        if args.command == 'test':
            record = lab.run_tests(workspace(args.workspace), args.label)
            return 0 if lab.clean_pass(record) else (1 if record['state'] == 'FAIL' else 2)
        elif args.command == 'gate':
            gate(args.workspace, args.review)
        else:
            {'init': init, 'add-regression': add_regression, 'apply-fix': apply_fix,
             'packet': packet, 'review-template': review_template, 'demo': demo}[args.command](args.workspace)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f'BLOCKED: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    if sys.version_info < (3, 11):
        raise SystemExit('This pilot supports Python 3.11 or newer')
    raise SystemExit(main())
