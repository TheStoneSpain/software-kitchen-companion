"""Read-only, isolated probes of the supplied pipeline's actual gate definitions.

The export is not included in the companion. This compiles selected AST definitions
unchanged, with standard-library globals and explicit fakes for external operations.
It does NOT import the app, run pytest, launch agents, fetch Git or open a PR.
It is a focused characterization, not the original suite or a production patch.
"""
from __future__ import annotations

import argparse
import ast
import asyncio
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integrations'))
from reference_policy import coverage_problems


def definitions(path, names, namespace, *, owner=None):
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    body = tree.body
    if owner:
        body = next(node.body for node in body if isinstance(node, ast.ClassDef) and node.name == owner)
    picked = []
    for name in names:
        matches = [node for node in body if getattr(node, 'name', None) == name or
                   (isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets))]
        if len(matches) != 1:
            raise ValueError(f'Cannot identify {owner or "module"}.{name} in {path.name}')
        picked.append(matches[0])
    future = ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0)
    selected = ast.fix_missing_locations(ast.Module(body=[future, *picked], type_ignores=[]))
    exec(compile(selected, str(path), 'exec'), namespace)


def regression(checker):
    class DuplicateRegression(unittest.TestCase):
        def test_duplicate_rows_cannot_cover_three_distinct_criteria(self):
            self.assertFalse(checker(), 'AC2 and AC3 have no coverage rows')
    output = io.StringIO()
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(DuplicateRegression))
    log = output.getvalue().replace(str(Path(__file__).resolve()), '<companion>/tools/audit_reference.py')
    return dict(tests=result.testsRun, failures=len(result.failures), errors=len(result.errors)), log


def audit(root):
    paths = sorted(p for p in root.rglob('*') if p.is_file() and p.suffix in {'.py', '.md'})
    before = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    base = root / 'studio/pbi_studio/autopilot'
    ns = dict(__name__=__name__, ast=ast, re=re, json=json, dataclass=dataclass,
              Path=Path, Mapping=Mapping, Sequence=Sequence)
    definitions(base / 'change_proof.py', ['CandidateTest', 'bodies_by_test'], ns)
    definitions(base / 'ac_coverage.py', ['_SECTION', '_GIVEN', '_LABEL', 'map_path', 'criteria_count',
                'ac_coverage_check', '_entries', '_missing', '_candidate', '_exists'], ns)
    calls = []

    async def passing_tests(root, env, candidates):
        calls.append(len(candidates))
        return set(candidates)

    ns['run_tests'] = passing_tests
    with tempfile.TemporaryDirectory(prefix='reference-gate-probe-') as name:
        worktree = Path(name)
        plans = worktree / 'docs/plans'
        plans.mkdir(parents=True)
        (worktree / 'tests').mkdir()
        (worktree / 'tests/test_case.py').write_text('def test_existing():\n    assert True\n')
        (plans / '7-pbi.md').write_text('Acceptance criteria\nAC1: first\nAC2: second\nAC3: third\n')
        rows = [dict(ac='AC1', tests=['tests/test_case.py::test_existing']) for _ in range(3)]
        (plans / '7-ac-tests.json').write_text(json.dumps(rows))
        check = lambda: asyncio.run(ns['ac_coverage_check'](worktree, {}, '7'))
        original = check()
        red, red_log = regression(lambda: check()[0])
        green, green_log = regression(lambda: not coverage_problems(['AC1', 'AC2', 'AC3'], rows) and check()[0])
        assert red == dict(tests=1, failures=1, errors=0), red_log
        assert green == dict(tests=1, failures=0, errors=0), green_log
        valid = [dict(ac=ac, tests=['tests/test_case.py::test_existing']) for ac in ['AC1', 'AC2', 'AC3']]
        (plans / '7-ac-tests.json').write_text(json.dumps(valid))
        valid_passes = not coverage_problems(['AC1', 'AC2', 'AC3'], valid) and check()[0]
        assert valid_passes

        async def unavailable(*args):
            raise RuntimeError('deliberately unavailable test executor')

        ns['run_tests'] = unavailable
        unavailable_result = check()
        assert unavailable_result[:2] == (False, 2) and unavailable_result[3] is True

    definitions(base / 'driver.py', ['MAX_FIX_RUNS', 'STALLED_FIX_RUNS', 'REVIEW_FIX_ROUNDS'], ns)
    definitions(base / 'driver.py', ['_review', 'verify_and_fix'], ns, owner='Autopilot')
    review_calls, approvals = [], []

    async def review_once():
        review_calls.append('review')
        return 'fake review result'

    async def fix_review(findings):
        review_calls.append('fix')

    pilot = SimpleNamespace(state=SimpleNamespace(reviewed_head='', review_fixes=0), head=lambda: 'h1',
                            _review_once=review_once, _fix_review=fix_review,
                            _review_findings=lambda turn: 'Critical: unresolved defect',
                            _approve=lambda stage, message: approvals.append((stage, message)))
    asyncio.run(ns['_review'](pilot))
    assert pilot.state.review_fixes == 2 and approvals[0][0] == 'review'
    verify_calls = []

    async def unexpected_verify():
        verify_calls.append('verify')
        raise AssertionError('The source no longer takes the equal-HEAD shortcut')

    pilot = SimpleNamespace(state=SimpleNamespace(verified_head='h1'), head=lambda: 'h1', _verify=unexpected_verify)
    asyncio.run(ns['verify_and_fix'](pilot))
    assert verify_calls == []
    after = {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    assert before == after, 'The reference source changed during inspection'
    return dict(
        scope='Selected original AST definitions, unchanged; external executor, agent and persistence dependencies faked',
        original_suite='NOT RUN: parent repository and dependencies absent',
        source_files=len(before), source_unchanged=True, source_sha256=before,
        aggregate_sha256=hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest(),
        duplicate_ac=dict(original_verdict=list(original), red=red, green=green,
                          valid_map_passes=valid_passes, red_log=red_log, green_log=green_log,
                          fix_scope='Original teaching identity guard only; downloaded source not patched'),
        unavailable_test_executor=dict(verdict=list(unavailable_result),
                                       note='verify_branch accepts failed checks marked advisory, as observed in source'),
        unresolved_review=dict(review_calls=review_calls, approvals=approvals,
                               note='Internal stage approval, not a repository merge approval'),
        equal_head_cache=dict(verify_calls=len(verify_calls),
                             note='Method shortcut does not inspect working tree or target base'),
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.reference.resolve(strict=True)
    if args.output.resolve().is_relative_to(root):
        parser.error('Write the report outside the read-only reference')
    report = audit(root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: value for key, value in report.items() if key != 'source_sha256'}, indent=2))
