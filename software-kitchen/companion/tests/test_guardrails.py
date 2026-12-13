import io
import unittest
from unittest.mock import patch
from guardrails_lab import Violation, demo, generate_cases, main, run_checks


class GuardrailTests(unittest.TestCase):
    def test_seed_replays_the_generated_case_definitions(self):
        self.assertEqual(generate_cases(13, 12), generate_cases(13, 12))
        self.assertNotEqual(generate_cases(13, 12), generate_cases(14, 12))
        self.assertEqual({c['scenario'] for c in generate_cases(13, 8)},
                         {'happy', 'build_always_fail', 'stale_candidate', 'lost_ack',
                          'build_fail_once', 'verify_fail_once', 'review_changes_once',
                          'review_always_changes'})

    def test_sequences_exercise_persisted_limits_and_terminal_outcomes(self):
        result = run_checks(seed=29, cases=8)
        self.assertEqual(result['result'], 'PASS', result)
        outcomes = {r['case']['scenario']: r for r in result['records']}
        self.assertEqual(outcomes['build_always_fail']['state'], 'BLOCKED')
        self.assertEqual(outcomes['build_always_fail']['attempts']['build'],
                         outcomes['build_always_fail']['case']['attempt_limit'])
        self.assertEqual(outcomes['stale_candidate']['state'], 'BLOCKED')
        self.assertEqual(outcomes['lost_ack']['state'], 'PR_OPEN')
        self.assertEqual(outcomes['lost_ack']['attempts']['publish'], 2)

    def test_publication_mutation_is_killed_for_the_intended_property(self):
        result = demo(seed=13, cases=5)
        self.assertEqual(result['mutant'], 'KILLED', result)
        self.assertEqual(result['counterexample']['code'], 'PUBLICATION_EVIDENCE')
        self.assertEqual(result['counterexample']['case']['scenario'], 'stale_candidate')
        self.assertEqual((result['baseline'], result['restored']), ('PASS', 'PASS'))
        self.assertTrue(result['source_unchanged'])

    def test_case_budget_and_seed_are_bounded(self):
        for seed, cases in [(-1, 5), (2**32, 5), (13, 4), (13, 41), (True, 5)]:
            with self.subTest(seed=seed, cases=cases), self.assertRaises(ValueError):
                generate_cases(seed, cases)
        with patch('sys.argv', ['guardrails_lab.py', 'demo']), \
             patch('guardrails_lab.demo', side_effect=Violation('MUTATION_SETUP', 'Missing guard')), \
             patch('sys.stderr', new_callable=io.StringIO) as error:
            self.assertEqual(main(), 2)
            self.assertIn('Missing guard', error.getvalue())


if __name__ == '__main__':
    unittest.main()
