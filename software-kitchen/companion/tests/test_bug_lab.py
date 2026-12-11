import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import bug_lab
import lab


class BugLabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'bug-workspace'
        self.output = contextlib.redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def ready(self):
        return bug_lab.demo(self.path)

    def passing_review(self):
        return self.path / '.evidence' / 'simulated-review-pass.json'

    def test_demo_records_bug_failure_fix_and_unapproved_review(self):
        packet = self.ready()
        records = [json.loads(p.read_text()) for p in sorted((self.path / '.evidence').glob('????-run.json'))]
        self.assertEqual([r['result']['tests_run'] for r in records], [14, 18, 18])
        self.assertEqual([r['state'] for r in records], ['PASS', 'FAIL', 'PASS'])
        self.assertEqual(set(records[1]['result']['failures']), bug_lab.REGRESSIONS)
        gate = json.loads((self.path / '.evidence' / 'review-gate.json').read_text())
        self.assertEqual(gate['state'], 'REVIEW_EVIDENCE_COMPLETE')
        self.assertEqual(gate['review_mode'], 'SIMULATED')
        self.assertEqual(gate['approval'], 'NOT_GRANTED')
        self.assertEqual(packet['merge'], 'NOT_PERFORMED')

    def test_missing_regression_is_not_ready(self):
        self.ready()
        (self.path / 'tests' / 'test_promotion_regression.py').unlink()
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'missing'):
            bug_lab.packet(self.path)

    def test_green_without_matching_red_is_not_ready(self):
        bug_lab.init(self.path)
        lab.run_tests(self.path)
        bug_lab.add_regression(self.path)
        bug_lab.apply_fix(self.path)
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'RED'):
            bug_lab.packet(self.path)

    def test_stale_evidence_blocks_review_gate(self):
        self.ready()
        with (self.path / 'kitchen' / 'booking.py').open('a') as f:
            f.write('\n# changed after verification\n')
        with self.assertRaisesRegex(ValueError, 'Evidence is stale'):
            bug_lab.gate(self.path, self.passing_review())
        saved = json.loads((self.path / '.evidence' / 'review-gate.json').read_text())
        self.assertEqual(saved['state'], 'BLOCKED')
        self.assertEqual(saved['approval'], 'NOT_GRANTED')

    def test_rerunning_tests_does_not_refresh_old_review(self):
        self.ready()
        with (self.path / 'kitchen' / 'booking.py').open('a') as f:
            f.write('\n# new reviewed content required\n')
        lab.run_tests(self.path)
        bug_lab.packet(self.path)
        with self.assertRaisesRegex(ValueError, 'Review is stale'):
            bug_lab.gate(self.path, self.passing_review())

    def test_pass_verdict_cannot_hide_open_blocker(self):
        self.ready()
        with self.assertRaisesRegex(ValueError, 'Unresolved blocking finding: R1'):
            bug_lab.gate(self.path, self.path / '.evidence' / 'simulated-review-blocked.json')

    def test_template_is_not_a_completed_review(self):
        self.ready()
        with self.assertRaisesRegex(ValueError, 'Reviewer name is required'):
            bug_lab.gate(self.path, self.path / '.evidence' / 'review.json')

    def test_review_checks_must_be_complete_true_booleans(self):
        self.ready()
        target = self.passing_review()
        original = json.loads(target.read_text())
        for value in (False, 'true', 1, None):
            with self.subTest(value=value):
                modified = json.loads(json.dumps(original))
                modified['checks']['root_cause'] = value
                lab.write_json(target, modified)
                with self.assertRaisesRegex(ValueError, 'incomplete'):
                    bug_lab.gate(self.path, target)
        del original['checks']['root_cause']
        lab.write_json(target, original)
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            bug_lab.gate(self.path, target)

    def test_skipped_test_is_incomplete(self):
        self.ready()
        (self.path / 'tests' / 'test_skip.py').write_text(
            "import unittest\nclass Skips(unittest.TestCase):\n"
            "    @unittest.skip('unavailable check')\n"
            "    def test_check(self):\n        pass\n")
        self.assertEqual(lab.run_tests(self.path)['state'], 'INCOMPLETE')
        with self.assertRaisesRegex(ValueError, 'Latest run'):
            bug_lab.packet(self.path)

    def test_import_error_is_not_a_regression_reproduction(self):
        bug_lab.init(self.path)
        (self.path / 'tests' / 'test_broken.py').write_text('import absent_promotion_dependency\n')
        self.assertEqual(lab.run_tests(self.path)['state'], 'ERROR')
        with self.assertRaisesRegex(ValueError, 'Latest run'):
            bug_lab.packet(self.path)

    def test_duplicate_behavior_ids_do_not_cover_missing_behavior(self):
        self.ready()
        target = self.path / 'ticket.json'
        ticket = json.loads(target.read_text())
        ticket['acceptance_criteria'][1]['id'] = 'B1'
        lab.write_json(target, ticket)
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'unique and complete'):
            bug_lab.packet(self.path)

    def test_apply_fix_preserves_manual_work(self):
        bug_lab.init(self.path)
        target = self.path / 'kitchen' / 'booking.py'
        target.write_text(target.read_text() + '\n# learner edit\n')
        with self.assertRaisesRegex(ValueError, 'preserving your edits'):
            bug_lab.apply_fix(self.path)
        self.assertIn('learner edit', target.read_text())

    def test_changed_regression_requires_new_red(self):
        self.ready()
        target = self.path / 'tests' / 'test_promotion_regression.py'
        target.write_text(target.read_text() + '\n# changed test content\n')
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'matching RED'):
            bug_lab.packet(self.path)

    def test_feature_workspace_is_not_a_bug_workspace(self):
        lab.init(self.path)
        with self.assertRaisesRegex(ValueError, 'Chapter 5'):
            bug_lab.apply_fix(self.path)


if __name__ == '__main__':
    unittest.main()
