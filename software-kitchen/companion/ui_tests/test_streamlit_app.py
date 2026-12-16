"""Optional UI checks; install requirements-ui.txt before running this suite."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / 'streamlit_app.py'


class StreamlitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        env = patch.dict(os.environ, {'SOFTWARE_KITCHEN_DATA_DIR': str(Path(self.temp.name) / 'factory')})
        env.start()
        self.addCleanup(env.stop)
        self.app = AppTest.from_file(str(APP), default_timeout=30).run()

    def click(self, label):
        next(button for button in self.app.button if button.label == label).click().run()
        self.assertFalse(self.app.exception)

    def test_feature_replay_and_navigation_do_not_advance(self):
        self.assertFalse(self.app.exception)
        self.click('Start a new run')
        self.click('Run planning')
        self.click('Run build and TDD')
        self.assertIn('BUILT', [m.value for m in self.app.metric])
        checkpoint = next(widget for widget in self.app.selectbox
                          if widget.label == 'Inspect a recorded checkpoint')
        self.assertEqual(len(checkpoint.options), 4)
        checkpoint.select(1).run()
        self.assertTrue(any('AssertionError' in code.value for code in self.app.code))
        self.assertIn('2', [str(m.value) for m in self.app.metric])
        self.app.run()
        self.assertIn('2', [str(m.value) for m in self.app.metric])

    def test_bug_to_pr_then_explicit_lifecycle(self):
        self.app.selectbox(key='kind').select('bug').run()
        self.click('Start a new run')
        for label in ['Run planning', 'Run build and TDD', 'Run verification',
                      'Run simulated review', 'Open simulated PR']:
            self.click(label)
        self.assertIn('PR_OPEN', [m.value for m in self.app.metric])
        self.assertFalse(any(b.label == 'Simulate merge' for b in self.app.button))
        self.click('Simulate approval')
        self.click('Simulate merge')
        self.click('Simulate release')
        self.assertIn('RELEASED', [m.value for m in self.app.metric])

    def test_missing_test_shows_block_and_removes_advance(self):
        self.app.selectbox(key='scenario').select('missing_test').run()
        self.click('Start a new run')
        for label in ['Run planning', 'Run build and TDD', 'Run verification']:
            self.click(label)
        self.assertIn('BLOCKED', [m.value for m in self.app.metric])
        self.assertFalse(any(b.key == 'advance' for b in self.app.button))
        self.assertTrue(self.app.warning)

    def test_new_app_session_resumes_persisted_job(self):
        self.click('Start a new run')
        self.click('Run planning')
        self.app = AppTest.from_file(str(APP), default_timeout=30).run()
        self.assertFalse(self.app.exception)
        self.assertIn('PLANNED', [m.value for m in self.app.metric])
        self.assertTrue(any(b.label == 'Run build and TDD' for b in self.app.button))


if __name__ == '__main__':
    unittest.main()
