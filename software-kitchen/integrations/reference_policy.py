"""Original teaching policy for a pipeline publication boundary, not a live adapter.

Run with: python3 -B integrations/reference_policy.py demo
No source export, third-party packages, model, Git or remote service is needed.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
import unittest


def coverage_problems(expected: list[str], rows: list[dict]) -> list[str]:
    """One explicit row per accepted AC; test execution is a separate check."""
    if not expected or any(not isinstance(ac, str) or not ac.strip() for ac in expected):
        return ['Accepted criteria must have nonblank IDs']
    if len(set(expected)) != len(expected):
        return ['Accepted criteria repeat an ID']
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        return ['Coverage must be a list of objects']
    ids = [row.get('ac') for row in rows]
    if any(not isinstance(ac, str) or not ac.strip() for ac in ids):
        return ['Every coverage row needs an explicit AC ID']
    problems = []
    duplicates = sorted(ac for ac, count in Counter(ids).items() if count > 1)
    missing, unknown = sorted(set(expected) - set(ids)), sorted(set(ids) - set(expected))
    for label, values in [('Duplicate', duplicates), ('Missing', missing), ('Unknown', unknown)]:
        if values:
            problems.append(f'{label} criteria: {", ".join(values)}')
    for row in rows:
        tests = row.get('tests')
        if not isinstance(tests, list) or not tests or any(not isinstance(t, str) or not t.strip() for t in tests):
            problems.append(f'{row["ac"]}: name at least one test')
    return problems


def publication_problems(*, expected, rows, required, checks,
                         verified, reviewed, current, review) -> list[str]:
    """All required checks must PASS. An advisory cannot waive required evidence.

    Revision values and review data are supplied by the caller. This function does
    not authenticate them, compute hashes or enforce a repository protection rule.
    """
    problems = coverage_problems(expected, rows)
    if not required or len(set(required)) != len(required):
        problems.append('Required checks must be nonempty and unique')
    for name in required:
        if checks.get(name) != 'PASS':
            problems.append(f'Required check {name}: {checks.get(name, "MISSING")}')
    for key in ('head', 'base', 'tree', 'ticket', 'policy'):
        if not current.get(key) or verified.get(key) != current[key] or reviewed.get(key) != current[key]:
            problems.append(f'Stale or missing {key} evidence')
    if review != 'PASS':
        problems.append(f'Review not cleared: {review}')
    return problems


def example():
    ids = ['AC1', 'AC2', 'AC3']
    revision = dict(head='h1', base='b1', tree='t1', ticket='r1', policy='p1')
    return dict(expected=ids, rows=[dict(ac=ac, tests=['test_' + ac]) for ac in ids],
                required=['tests', 'change_proof'], checks=dict(tests='PASS', change_proof='PASS'),
                verified=revision.copy(), reviewed=revision.copy(), current=revision.copy(), review='PASS')


class PolicyTests(unittest.TestCase):
    def test_complete_candidate_is_eligible_for_publication_only(self):
        self.assertEqual(publication_problems(**example()), [])

    def test_duplicate_rows_do_not_replace_missing_criteria(self):
        data = example()
        data['rows'] = [dict(ac='AC1', tests=['test_existing']) for _ in range(3)]
        self.assertEqual(coverage_problems(data['expected'], data['rows']),
                         ['Duplicate criteria: AC1', 'Missing criteria: AC2, AC3'])

    def test_invalid_maps_block(self):
        for rows in [[], [dict(ac='AC99', tests=['x'])], [dict(ac='AC1', tests=[])],
                     [dict(tests=['x'])], [None]]:
            with self.subTest(rows=rows):
                self.assertTrue(coverage_problems(['AC1'], rows))
        self.assertTrue(coverage_problems(['AC1', 'AC1'], []))

    def test_unavailable_missing_failed_or_advisory_required_checks_block(self):
        for status in ['ERROR', 'INCOMPLETE', 'FAIL', 'ADVISORY', None]:
            data = example()
            data['checks']['tests'] = status
            with self.subTest(status=status):
                self.assertTrue(publication_problems(**data))

    def test_each_revision_input_must_match(self):
        for snapshot in ('current', 'verified', 'reviewed'):
            for key in example()['current']:
                data = example()
                data[snapshot][key] += '-changed'
                with self.subTest(snapshot=snapshot, key=key):
                    self.assertIn(f'Stale or missing {key} evidence', publication_problems(**data))

    def test_exhausted_review_is_not_clearance(self):
        for review in ['CHANGES', 'EXHAUSTED', 'MISSING']:
            data = example()
            data['review'] = review
            with self.subTest(review=review):
                self.assertTrue(publication_problems(**data))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['demo'])
    parser.parse_args()
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(PolicyTests))
    print(json.dumps({'tests': result.testsRun, 'success': result.wasSuccessful(),
                      'scope': 'Original policy example; no live pipeline integration or approval'}))
    raise SystemExit(0 if result.wasSuccessful() else 1)
