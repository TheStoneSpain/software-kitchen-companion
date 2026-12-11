import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import lab


class LabTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'workspace'
        self.output = contextlib.redirect_stdout(io.StringIO())
        self.output.__enter__()
        self.addCleanup(self.output.__exit__, None, None, None)

    def ready(self):
        return lab.demo(self.path)

    def test_demo_records_real_red_green_and_refactor(self):
        packet = self.ready()
        records = [json.loads(p.read_text()) for p in sorted((self.path / '.evidence').glob('????-run.json'))]
        self.assertEqual([r['state'] for r in records], ['PASS', 'FAIL', 'PASS', 'PASS'])
        self.assertEqual([r['result']['tests_run'] for r in records], [4, 8, 8, 8])
        self.assertEqual(set(records[1]['result']['failures']), lab.FEATURE)
        self.assertEqual(packet['state'], 'READY_FOR_HUMAN_REVIEW')
        self.assertEqual(packet['merge'], 'NOT_PERFORMED')

    def test_init_preserves_existing_directory(self):
        self.path.mkdir()
        sentinel = self.path / 'notes.txt'
        sentinel.write_text('keep')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            lab.init(self.path)
        self.assertEqual(sentinel.read_text(), 'keep')

    def test_apply_preserves_manual_edits(self):
        lab.init(self.path)
        target = self.path / 'kitchen' / 'booking.py'
        target.write_text(target.read_text() + '\n# learner change\n')
        with self.assertRaisesRegex(ValueError, 'preserving your edits'):
            lab.apply(self.path, 'green')
        self.assertIn('learner change', target.read_text())

    def test_packet_rejects_stale_code(self):
        self.ready()
        with (self.path / 'kitchen' / 'booking.py').open('a') as handle:
            handle.write('\n# changed after verification\n')
        with self.assertRaisesRegex(ValueError, 'stale'):
            lab.packet(self.path)

    def test_packet_rejects_missing_required_test(self):
        self.ready()
        (self.path / 'tests' / 'test_waitlist.py').unlink()
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'missing'):
            lab.packet(self.path)

    def test_duplicate_acceptance_id_is_not_coverage(self):
        self.ready()
        target = self.path / 'ticket.json'
        data = json.loads(target.read_text())
        data['acceptance_criteria'][1]['id'] = 'AC1'
        lab.write_json(target, data)
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'unique and complete'):
            lab.packet(self.path)

    def test_green_without_red_is_insufficient(self):
        lab.init(self.path)
        lab.add_tests(self.path)
        lab.apply(self.path, 'green')
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'RED'):
            lab.packet(self.path)

    def test_red_without_baseline_is_insufficient(self):
        lab.init(self.path)
        lab.add_tests(self.path)
        lab.run_tests(self.path)
        lab.apply(self.path, 'green')
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'baseline'):
            lab.packet(self.path)

    def test_skipped_test_is_incomplete_not_pass(self):
        self.ready()
        (self.path / 'tests' / 'test_skip.py').write_text(
            "import unittest\nclass Skips(unittest.TestCase):\n"
            "    @unittest.skip('missing dependency')\n"
            "    def test_check(self):\n        pass\n")
        result = lab.run_tests(self.path)
        self.assertEqual(result['state'], 'INCOMPLETE')
        with self.assertRaisesRegex(ValueError, 'Latest run'):
            lab.packet(self.path)

    def test_broken_import_is_error_not_red(self):
        lab.init(self.path)
        (self.path / 'tests' / 'test_broken.py').write_text('import absent_kitchen_dependency\n')
        self.assertEqual(lab.run_tests(self.path)['state'], 'ERROR')

    def test_changed_tests_invalidate_old_red(self):
        self.ready()
        target = self.path / 'tests' / 'test_waitlist.py'
        target.write_text(target.read_text() + '\n# revised acceptance test\n')
        lab.run_tests(self.path)
        with self.assertRaisesRegex(ValueError, 'RED'):
            lab.packet(self.path)

    def test_symlink_is_rejected(self):
        lab.init(self.path)
        (self.path / 'link').symlink_to(self.path / 'ticket.json')
        with self.assertRaisesRegex(ValueError, 'Symlinks'):
            lab.workspace(self.path)


if __name__ == '__main__':
    unittest.main()
