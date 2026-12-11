#!/usr/bin/env python3
"""Original reconstruction: counts do not prove acceptance-criterion identity."""
import argparse
import io
import json
import unittest


def count_only(expected, rows):
    return len(rows) >= len(expected)


def identity_coverage(expected, rows):
    if not isinstance(expected, list) or not isinstance(rows, list) or not expected:
        return False
    if any(not isinstance(value, str) or not value.strip() for value in expected):
        return False
    if len(set(expected)) != len(expected):
        return False
    ids = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'id', 'tests'}:
            return False
        if not isinstance(row['id'], str) or not isinstance(row['tests'], list) or not row['tests']:
            return False
        if any(not isinstance(test, str) or not test.strip() for test in row['tests']):
            return False
        ids.append(row['id'])
    return len(ids) == len(set(ids)) and set(ids) == set(expected)


def demo():
    expected = ['AC1', 'AC2', 'AC3']
    duplicates = [{'id': 'AC1', 'tests': ['test_existing']} for _ in range(3)]
    def suite(checker):
        class Regression(unittest.TestCase):
            def test_duplicate_rows_cannot_cover_distinct_criteria(self):
                self.assertFalse(checker(expected, duplicates))
        return unittest.defaultTestLoader.loadTestsFromTestCase(Regression)
    outcomes = []
    for label, checker in [('RED', count_only), ('GREEN', identity_coverage)]:
        output = io.StringIO()
        result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite(checker))
        print(output.getvalue())
        outcomes.append({'phase': label, 'run': result.testsRun, 'failures': len(result.failures), 'errors': len(result.errors)})
    if outcomes != [{'phase': 'RED', 'run': 1, 'failures': 1, 'errors': 0},
                    {'phase': 'GREEN', 'run': 1, 'failures': 0, 'errors': 0}]:
        raise ValueError('The expected regression sequence did not occur')
    valid = [{'id': item, 'tests': ['test_' + item]} for item in expected]
    if not identity_coverage(expected, valid):
        raise ValueError('Valid identity coverage was rejected')
    print(json.dumps({'sequence': outcomes, 'valid_map': 'PASS',
                      'limitation': 'Checks map identity only; execution and semantic test relevance are separate'}))
    return outcomes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['demo'])
    parser.parse_args()
    demo()
