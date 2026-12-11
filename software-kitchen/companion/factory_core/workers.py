"""Authored fake workers. Only the test commands execute real product behavior."""
import contextlib
import io
import json
from pathlib import Path
import lab
import bug_lab

SCENARIOS = {'happy', 'build_fail_once', 'build_always_fail', 'review_changes_once',
             'review_always_changes', 'invalid_plan', 'verify_fail_once', 'missing_test'}


def ticket(kind):
    source = lab.FIXTURES if kind == 'feature' else bug_lab.FIXTURES
    return json.loads((source / 'ticket.json').read_text())


def plan(kind, scenario):
    result = {'schema': 1, 'kind': kind, 'ticket': ticket(kind), 'mode': 'SIMULATED'}
    if scenario == 'invalid_plan':
        result['ticket']['acceptance_criteria'][1]['id'] = result['ticket']['acceptance_criteria'][0]['id']
    return result


def validate_plan(result, kind):
    if not isinstance(result, dict) or (type(result.get('schema')) is not int or result.get('schema') != 1) or result.get('kind') != kind:
        raise ValueError('Planner returned an invalid envelope')
    if result.get('mode') != 'SIMULATED' or result.get('ticket') != ticket(kind):
        raise ValueError('Planner output does not match the bounded teaching ticket')
    return result


def build(kind, scenario, attempt, destination):
    if scenario == 'build_always_fail' or (scenario == 'build_fail_once' and attempt == 1):
        raise RuntimeError('Simulated builder failure')
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        if kind == 'feature':
            path = lab.init(destination)
            lab.require(lab.clean_pass(lab.run_tests(path, 'baseline')), 'Baseline failed')
            lab.add_tests(path)
            red = lab.run_tests(path, 'red')
            lab.require(red['state'] == 'FAIL' and set(red['result']['failures']) == lab.FEATURE,
                        'Expected feature RED was not observed')
            lab.apply(path, 'green')
            lab.require(lab.clean_pass(lab.run_tests(path, 'green')), 'GREEN failed')
            lab.apply(path, 'refactor')
            lab.require(lab.clean_pass(lab.run_tests(path, 'refactor')), 'Refactor failed')
        else:
            path = bug_lab.init(destination)
            lab.require(lab.clean_pass(lab.run_tests(path, 'baseline')), 'Baseline failed')
            bug_lab.add_regression(path)
            red = lab.run_tests(path, 'red')
            lab.require(red['state'] == 'FAIL' and set(red['result']['failures']) == bug_lab.REGRESSIONS,
                        'Expected bug RED was not observed')
            bug_lab.apply_fix(path)
            lab.require(lab.clean_pass(lab.run_tests(path, 'green')), 'Bug fix failed')
    (path / '.evidence' / 'builder-output.txt').write_text(output.getvalue())
    if scenario == 'missing_test':
        test = 'test_waitlist.py' if kind == 'feature' else 'test_promotion_regression.py'
        (path / 'tests' / test).unlink()
    return path


def verify(kind, candidate, scenario, attempt):
    if scenario == 'verify_fail_once' and attempt == 1:
        raise RuntimeError('Simulated transient verifier unavailability')
    with contextlib.redirect_stdout(io.StringIO()):
        record = lab.run_tests(candidate, 'factory-verify')
        lab.require(lab.clean_pass(record), 'Required product suite did not pass')
        packet = lab.packet(candidate) if kind == 'feature' else bug_lab.packet(candidate)
    return packet


def review(snapshot, scenario, attempt):
    change = scenario == 'review_always_changes' or (scenario == 'review_changes_once' and attempt == 1)
    return {'schema': 1, 'mode': 'SIMULATED', 'snapshot_sha256': snapshot,
            'verdict': 'CHANGES' if change else 'PASS',
            'findings': [{'id': 'SIM-1', 'blocking': True, 'status': 'OPEN',
                          'note': 'Authored review-rework fixture, not an actual code finding.'}] if change else []}


def validate_review(result, snapshot):
    if not isinstance(result, dict) or (type(result.get('schema')) is not int or result.get('schema') != 1) or result.get('mode') != 'SIMULATED':
        raise ValueError('Invalid reviewer envelope')
    if result.get('snapshot_sha256') != snapshot or result.get('verdict') not in ('PASS', 'CHANGES'):
        raise ValueError('Review is stale or has an invalid verdict')
    findings = result.get('findings')
    if not isinstance(findings, list):
        raise ValueError('Review findings must be a list')
    seen = set()
    for finding in findings:
        if not isinstance(finding, dict) or not isinstance(finding.get('id'), str) or not finding['id'] or finding['id'] in seen:
            raise ValueError('Review finding identities must be unique')
        seen.add(finding['id'])
        if type(finding.get('blocking')) is not bool or finding.get('status') not in ('OPEN', 'RESOLVED'):
            raise ValueError('Invalid finding disposition')
        if result['verdict'] == 'PASS' and finding['blocking'] and finding['status'] == 'OPEN':
            raise ValueError('PASS cannot conceal an open blocker')
    return result
