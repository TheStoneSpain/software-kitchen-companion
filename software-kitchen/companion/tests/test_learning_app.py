"""Exercise the learning interface's boundaries with real temporary factories."""
import tempfile
import unittest
from pathlib import Path

import learning_app as app


class LearningAppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'factory'

    def create(self, kind='feature', scenario='happy', attempts=3):
        return app.create_run(self.root, kind, scenario, attempts)['id']

    def advance(self, job, count):
        for _ in range(count):
            app.perform(self.root, job, 'step')
        return app.inspect_run(self.root, job)

    def test_feature_evidence_and_resume_do_not_rerun_tests(self):
        job = self.create()
        view = self.advance(job, 2)
        self.assertEqual(view['job']['state'], 'BUILT')
        self.assertEqual([(r['label'], r['state'], r['result']['tests_run'])
                          for r in view['records']],
                         [('baseline', 'PASS', 4), ('red', 'FAIL', 8),
                          ('green', 'PASS', 8), ('refactor', 'PASS', 8)])
        self.assertEqual(len(view['records'][1]['result']['failures']), 4)
        self.assertIn('AssertionError', view['records'][1]['output'])
        self.assertEqual(view, app.inspect_run(self.root, job))
        self.assertEqual(app.list_runs(self.root)[0]['id'], job)

    def test_bug_needs_separate_approval_merge_and_release(self):
        job = self.create('bug')
        with self.assertRaises(ValueError):
            app.perform(self.root, job, 'approve')
        view = self.advance(job, 5)
        self.assertEqual(view['job']['state'], 'PR_OPEN')
        self.assertEqual([r['result']['tests_run'] for r in view['records']], [14, 18, 18, 18])
        self.assertEqual(app.next_action(view['job']), ('approve', 'Simulate approval'))
        for action, state in [('approve', 'APPROVED'), ('merge', 'MERGED'), ('release', 'RELEASED')]:
            app.perform(self.root, job, action)
            self.assertEqual(app.inspect_run(self.root, job)['job']['state'], state)
        self.assertIsNone(app.next_action(app.inspect_run(self.root, job)['job']))

    def test_missing_test_blocks_even_when_remaining_tests_pass(self):
        job = self.create(scenario='missing_test')
        view = self.advance(job, 3)
        self.assertEqual(view['job']['state'], 'BLOCKED')
        self.assertEqual(view['records'][-1]['state'], 'PASS')
        self.assertIsNone(view['job']['pr'])
        self.assertIsNone(app.next_action(view['job']))
        self.assertNotEqual(view['gates']['Verification']['status'], 'PASS')

    def test_retry_budget_persists_and_blocked_run_cannot_advance(self):
        job = self.create(scenario='build_always_fail', attempts=2)
        self.advance(job, 2)
        view = self.advance(job, 1)
        self.assertEqual(view['job']['state'], 'BLOCKED')
        self.assertEqual(view['job']['attempts']['build'], 2)
        before = view['events']
        app.perform(self.root, job, 'step')
        self.assertEqual(before, app.inspect_run(self.root, job)['events'])

    def test_review_changes_require_another_build_and_verification(self):
        job = self.create(scenario='review_changes_once')
        view = self.advance(job, 4)
        self.assertEqual(view['job']['state'], 'PLANNED')
        self.assertEqual(view['gates']['Review']['status'], 'CHANGES')
        self.assertNotEqual(view['gates']['Verification']['status'], 'PASS')
        self.assertEqual(app.next_action(view['job']), ('step', 'Run build and TDD'))
        view = self.advance(job, 4)
        self.assertEqual(view['job']['state'], 'PR_OPEN')
        self.assertEqual(view['job']['attempts']['build'], 2)

    def test_changed_candidate_is_stale_and_cannot_be_approved(self):
        job = self.create()
        view = self.advance(job, 5)
        code = self.root / view['job']['candidate'] / 'kitchen' / 'booking.py'
        code.write_text(code.read_text() + '\n# changed after review\n')
        view = app.inspect_run(self.root, job)
        self.assertEqual(view['gates']['Verification']['status'], 'STALE')
        self.assertEqual(view['gates']['Review']['status'], 'STALE')
        with self.assertRaises(ValueError):
            app.perform(self.root, job, 'approve')

    def test_unknown_action_does_not_change_persisted_history(self):
        job = self.create()
        before = app.inspect_run(self.root, job)
        with self.assertRaises(ValueError):
            app.perform(self.root, job, 'arbitrary-command')
        self.assertEqual(before, app.inspect_run(self.root, job))


if __name__ == '__main__':
    unittest.main()
