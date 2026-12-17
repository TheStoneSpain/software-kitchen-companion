"""Run the reader exercises and harness in a fresh temporary copy; stdlib only."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def main():
    source = Path(__file__).resolve().parents[1] / 'software-kitchen'
    results = []
    with tempfile.TemporaryDirectory(prefix='software-kitchen-check-') as name:
        work = Path(name) / 'software-kitchen'
        shutil.copytree(source, work, ignore=shutil.ignore_patterns('__pycache__', '.runs', '.factory'))
        workshop = source.parent / 'community'
        for script, args, expected in (
            ('test_kitchen.py', [], 'Ran 9 tests'),
            ('prepare_examples.py', [], '26 proposed routing examples matched'),
            ('kitchen.py', ['demo'], 'q17 FINDINGS\nm84 NO_FINDINGS\nh29 NO_FINDINGS\nv53 FINDINGS'),
        ):
            run = subprocess.run([sys.executable, '-B', script, *args], cwd=workshop,
                                 capture_output=True, text=True, timeout=30)
            if run.returncode or expected not in (run.stdout + run.stderr):
                raise RuntimeError(f'{script} failed\n{run.stdout}\n{run.stderr}')
            results.append({'check': 'community/' + script, 'result': 'PASS'})
        cases = [
            (['-m', 'unittest', 'discover', '-s', 'tests', '-v'], 'harness'),
            (['../integrations/reference_policy.py', 'demo'], 'policy'),
            (['lab.py', 'demo', '--workspace', '.runs/feature'], 'feature'),
            (['bug_lab.py', 'demo', '--workspace', '.runs/bug'], 'bug'),
            (['coverage_lab.py', 'demo'], 'coverage'),
            (['guardrails_lab.py', 'demo', '--seed', '13', '--cases', '12'], 'guardrails'),
            (['factory.py', 'evaluate'], 'adapter'),
            (['factory.py', 'capstone', '--root', '.factory/capstone'], 'capstone'),
        ]
        for args, label in cases:
            run = subprocess.run([sys.executable, '-B', *args], cwd=work / 'companion',
                                 capture_output=True, text=True, timeout=180)
            if run.returncode:
                raise RuntimeError(f'{label} failed ({run.returncode})\n{run.stdout}\n{run.stderr}')
            if label in {'harness', 'policy'}:
                count = 62 if label == 'harness' else 6
                if f'Ran {count} tests' not in run.stderr or not run.stderr.rstrip().endswith('OK'):
                    raise RuntimeError(f'Unexpected {label} result\n{run.stderr}')
            elif label == 'guardrails':
                data = json.loads(run.stdout)
                assert data['result'] == 'PASS' and data['mutant'] == 'KILLED', data
                assert data['counterexample']['code'] == 'PUBLICATION_EVIDENCE', data
                assert data['baseline'] == data['restored'] == 'PASS', data
                assert data['source_unchanged'] is True, data
            elif label == 'adapter':
                data = json.loads(run.stdout)
                assert data['matched'] == data['total'] == 7, data
            elif label == 'capstone':
                data = json.loads(run.stdout)
                assert data['capstone'] == 'PASS', data
                assert data['states'] == {'RELEASED': 2, 'PR_OPEN': 3, 'BLOCKED': 2}, data
                assert data['stage_attempts'] == 37, data
            results.append({'check': label, 'result': 'PASS'})
            print(f'{label}: PASS', flush=True)
    print(json.dumps({'python': sys.version.split()[0], 'checks': results, 'result': 'PASS'}, indent=2))


if __name__ == '__main__':
    main()
