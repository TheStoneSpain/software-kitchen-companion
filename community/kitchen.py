"""Offline brief assembler and read-only review exercise. Python 3.11+."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def parse(raw):
    def unique(items):
        if len(dict(items)) != len(items):
            raise ValueError('Duplicate JSON field')
        return dict(items)

    def invalid(value):
        raise ValueError(f'Invalid JSON number {value}')

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def read_json(path):
    return parse(path.read_text(encoding='utf-8'))


ROLES = read_json(ROOT / 'catalog.json')
CASES = ('q17', 'm84', 'h29', 'v53')
TICKETS = ('WK-001', 'WK-002')


def read_card(folder, name):
    return (ROOT / folder / (name + '.md')).read_text(encoding='utf-8').strip()


def brief(role, ticket):
    if role not in ROLES or ticket not in TICKETS:
        raise ValueError('Unknown role or ticket')
    parts = [read_card('agents', role)]
    parts.extend(read_card('skills', name) for name in ROLES[role])
    parts.extend(['## Teaching ticket', (ROOT / 'tickets' / (ticket + '.json')).read_text(encoding='utf-8')])
    return '\n\n'.join(parts)


def digest(payload):
    data = json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def packet(case):
    if case not in CASES:
        raise ValueError('Unknown case')
    data = read_json(ROOT / 'cases' / (case + '.json'))
    data['instructions'] = read_card('agents', 'reviewer') + '\n\n' + read_card('protocol', 'review')
    data['case'] = case
    data['digest'] = digest(data)
    return data


def check(case, response):
    """Check correspondence and structure. Semantic accuracy requires a reader."""
    payload = dict(case)
    if payload.pop('digest') != digest(payload):
        raise ValueError('Case has changed')
    keys = {'case', 'digest', 'status', 'covered', 'findings', 'gaps'}
    if type(response) is not dict or set(response) != keys:
        raise ValueError('Unexpected response fields')
    if any(response[k] != case[k] for k in ('case', 'digest')):
        raise ValueError('Response belongs to a different case or revision')
    covered, findings, gaps = (response[k] for k in ('covered', 'findings', 'gaps'))
    if any(type(x) is not list for x in (covered, findings, gaps)):
        raise ValueError('Expected three lists')
    if (any(type(c) is not str or c not in case['criteria'] for c in covered)
            or len(set(covered)) != len(covered)):
        raise ValueError('Unknown or repeated criterion')
    if any(type(g) is not str or not g.strip() for g in gaps):
        raise ValueError('Describe each evidence gap')
    for item in findings:
        if type(item) is not dict or set(item) != {'criterion', 'path', 'line', 'reason', 'severity'}:
            raise ValueError('Invalid finding fields')
        path, line, reason = item['path'], item['line'], item['reason']
        if (item['criterion'] not in covered or item['severity'] not in ('blocker', 'note')
                or type(path) is not str or path not in case['files']
                or type(line) is not int or not 1 <= line <= len(case['files'][path].splitlines())
                or type(reason) is not str or not reason.strip()):
            raise ValueError('Check criterion, severity, source location and reason')
    if response['status'] == 'inconclusive' and gaps:
        return 'INCONCLUSIVE'
    if response['status'] != 'complete' or gaps or set(covered) != set(case['criteria']):
        raise ValueError('Incomplete coverage or invalid status')
    return 'FINDINGS' if findings else 'NO_FINDINGS'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='operation', required=True)
    b = sub.add_parser('brief', help='Assemble a role, skills and a teaching ticket')
    b.add_argument('role', choices=ROLES)
    b.add_argument('ticket', choices=TICKETS)
    for name in ('case', 'check'):
        cmd = sub.add_parser(name)
        cmd.add_argument('case', choices=CASES)
        if name == 'check':
            cmd.add_argument('reply', type=Path)
    sub.add_parser('demo', help='Replay the four example review forms')
    args = parser.parse_args()
    if args.operation == 'brief':
        print(brief(args.role, args.ticket))
    elif args.operation == 'case':
        print(json.dumps(packet(args.case), indent=2))
    elif args.operation == 'demo':
        for name in CASES:
            result = check(packet(name), read_json(ROOT / 'samples' / (name + '.json')))
            print(name, result)
        print('Recorded examples only. No model call, job transition or approval.')
    else:
        try:
            print(check(packet(args.case), read_json(args.reply)))
        except (ValueError, OSError, RecursionError) as error:
            parser.exit(2, f'INCONCLUSIVE - {error}\n')


if __name__ == '__main__':
    main()
