"""Contract tests for the offline teaching kit. No network or generated code."""
import copy
import json
import unittest
from dataclasses import replace

import kitchen
from prepare_examples import Plan, Assessment, route


class PortableKit(unittest.TestCase):
    def setUp(self):
        self.case = kitchen.packet('q17')
        self.answer = kitchen.read_json(kitchen.ROOT / 'samples/q17.json')

    def test_both_tickets_have_complete_briefs(self):
        self.assertEqual(len(kitchen.ROLES), 9)
        referenced = set()
        for role, skills in kitchen.ROLES.items():
            for ticket in ('WK-001', 'WK-002'):
                brief = kitchen.brief(role, ticket)
                self.assertIn(ticket, brief)
                for skill in skills:
                    referenced.add(skill)
                    self.assertIn(kitchen.read_card('skills', skill), brief)
        self.assertEqual(referenced, {p.stem for p in (kitchen.ROOT / 'skills').glob('*.md')})

    def test_blind_packets(self):
        digests = set()
        for case in kitchen.CASES:
            packet = kitchen.packet(case)
            digests.add(packet['digest'])
            self.assertEqual(set(packet['files']), {'kitchen/app.py', 'kitchen/booking.py'})
            self.assertNotRegex(json.dumps(packet), r'buggy\.py|fixed\.py|starter\.py|Solution:|test_promotion_|test_waitlist\.|reported_behavior|checkpoint')
            self.assertEqual(len(packet['criteria']), 4)
        self.assertEqual(len(digests), 4)

    def test_all_recordings(self):
        counts = []
        for key in kitchen.CASES:
            response = kitchen.read_json(kitchen.ROOT / 'samples' / (key + '.json'))
            counts.append(kitchen.check(kitchen.packet(key), response))
        self.assertCountEqual(counts, ['FINDINGS', 'FINDINGS', 'NO_FINDINGS', 'NO_FINDINGS'])

    def test_incomplete_is_inconclusive(self):
        reply = dict(self.answer, status='inconclusive', gaps=['Missing evidence'], findings=[], covered=[])
        self.assertEqual(kitchen.check(self.case, reply), 'INCONCLUSIVE')

    def test_reject_stale_input_and_invented_authority(self):
        for change in (dict(digest='old'), dict(status='PASS'), dict(approve=True),
                       dict(status=True), dict(covered=['B1'] * 4), dict(covered=['X']),
                       dict(gaps=['Unanswered']), dict(tools=['publish'])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                kitchen.check(self.case, dict(self.answer, **change))
        for key in ('scenario', 'instructions', 'criteria', 'files', 'case'):
            changed = dict(self.case, **{key: 'different'})
            with self.assertRaises(ValueError):
                kitchen.check(changed, self.answer)

    def test_invalid_finding_is_rejected(self):
        for key, value in (('criterion', 'B5'), ('line', True), ('line', 0), ('line', 9999),
                           ('path', '../x'), ('reason', ' '), ('severity', 'pass')):
            reply = copy.deepcopy(self.answer)
            reply['findings'][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                kitchen.check(self.case, reply)

    def test_duplicate_keys_and_invalid_values(self):
        for raw in ('{"status":1,"status":2}', '{"value":NaN}'):
            with self.assertRaises(ValueError):
                kitchen.parse(raw)

    def test_unknown_selectors_cannot_read_other_files(self):
        for func, args in [(kitchen.packet, ('../x',)), (kitchen.brief, ('../x', 'WK-002')),
                           (kitchen.brief, ('scout', '../x'))]:
            with self.assertRaises(ValueError):
                func(*args)

    def test_prepare_routes(self):
        bug = Plan('demo', 'WK-002', 'base', 'tree', 'draft', 'queue', 'p1', ('contained',))
        feature = replace(bug, ticket='WK-001', impact=('interface',))
        tool = replace(bug, impact=('credentials',))
        self.assertEqual(route(bug)[0], 'SKIPPED')
        self.assertEqual(route(feature)[0], 'NEEDS_ARCHITECT')
        self.assertEqual(route(tool, Assessment(tool, 'clear'))[0], 'HOLD')
        self.assertEqual(route(tool, Assessment(tool, 'clear'), security_clearance=tool)[0], 'CLEARED')


if __name__ == '__main__':
    unittest.main()
