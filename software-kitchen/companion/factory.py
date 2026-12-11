#!/usr/bin/env python3
"""Run the persisted local software-factory course. All remote actions are simulated."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
from factory_core.engine import Factory, SimulatedCrash
from factory_core.adapters import evaluate
from factory_core.workers import SCENARIOS


def capstone(root):
    root = Path(root)
    if root.exists():
        raise ValueError('Capstone needs a fresh root')
    factory = Factory(root, create=True)
    try:
        cases = [('feature', 'feature', 'happy', 'PR_OPEN'),
                 ('bug', 'bug', 'happy', 'PR_OPEN'),
                 ('retry', 'feature', 'build_fail_once', 'PR_OPEN'),
                 ('exhausted', 'bug', 'build_always_fail', 'BLOCKED'),
                 ('review-rework', 'bug', 'review_changes_once', 'PR_OPEN'),
                 ('missing-evidence', 'feature', 'missing_test', 'BLOCKED')]
        for name, kind, scenario, expected in cases:
            factory.create(name, kind, scenario)
            result = factory.run(name)
            if result['state'] != expected:
                raise ValueError(f'Capstone {name}: expected {expected}, got {result["state"]}')
        factory.create('crash-recovery', 'feature')
        try:
            factory.run('crash-recovery', crash_after_publish=True)
        except SimulatedCrash:
            before = factory.remote.get('crash-recovery')['number']
        else:
            raise ValueError('Crash drill did not interrupt publication')
        factory.close()
        factory = Factory(root)
        recovered = factory.run('crash-recovery')
        if recovered['state'] != 'PR_OPEN' or recovered['pr'] != before:
            raise ValueError('Publication recovery duplicated or lost the PR')
        for name in ('feature', 'bug'):
            factory.approve(name, 'capstone-reader', simulate=True)
            factory.merge(name, simulate=True)
            factory.release(name, simulate=True)
        result = factory.metrics()
        result['capstone'] = 'PASS'
        result['exercises'] = ['feature', 'bug', 'transient retry', 'budget exhaustion',
                               'review rework', 'missing evidence', 'crash reconciliation',
                               'simulated approval, merge and release']
        return result
    finally:
        factory.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('create', 'run', 'status', 'events', 'recheck', 'approve', 'merge', 'release', 'metrics', 'capstone', 'evaluate'):
        p = sub.add_parser(name)
        if name != 'evaluate':
            p.add_argument('--root', required=True, type=Path)
        if name not in ('metrics', 'capstone', 'evaluate'):
            p.add_argument('--job', required=True)
        if name == 'create':
            p.add_argument('--kind', required=True, choices=['feature', 'bug'])
            p.add_argument('--scenario', choices=sorted(SCENARIOS), default='happy')
            p.add_argument('--attempts', type=int, default=3)
        if name == 'run':
            p.add_argument('--steps', type=int, default=100)
            p.add_argument('--crash-after-publish', action='store_true')
        if name in ('approve', 'merge', 'release'):
            p.add_argument('--simulate', action='store_true')
        if name == 'approve':
            p.add_argument('--actor', required=True)
    args = parser.parse_args()
    factory = None
    try:
        if args.command == 'evaluate':
            result = evaluate()
        elif args.command == 'capstone':
            result = capstone(args.root)
        else:
            factory = Factory(args.root, create=args.command == 'create')
            if args.command == 'create':
                result = factory.create(args.job, args.kind, args.scenario, args.attempts)
            elif args.command == 'run':
                result = factory.run(args.job, args.steps, args.crash_after_publish)
            elif args.command == 'status':
                result = factory.store.load(args.job)
            elif args.command == 'events':
                result = factory.store.events(args.job)
            elif args.command == 'metrics':
                result = factory.metrics()
            elif args.command == 'approve':
                result = factory.approve(args.job, args.actor, args.simulate)
            elif args.command in ('merge', 'release'):
                result = getattr(factory, args.command)(args.job, args.simulate)
            else:
                result = factory.recheck(args.job)
        print(json.dumps(result, indent=2))
        return 2 if isinstance(result, dict) and result.get('state') == 'BLOCKED' else 0
    except SimulatedCrash as exc:
        print(f'SIMULATED CRASH: {exc}', file=sys.stderr)
        return 75
    except (ValueError, OSError, RuntimeError) as exc:
        print(f'BLOCKED: {exc}', file=sys.stderr)
        return 2
    finally:
        if factory:
            factory.close()


if __name__ == '__main__':
    if sys.version_info < (3, 11):
        raise SystemExit('Use Python 3.11+ on macOS or Linux for the POSIX runner lock')
    raise SystemExit(main())
