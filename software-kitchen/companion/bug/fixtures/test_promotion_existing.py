import json
import subprocess
import sys
import unittest
from kitchen.booking import ReservationDesk


class PromotionExisting(unittest.TestCase):
    def full_desk(self):
        desk = ReservationDesk(2)
        for guest in ['Ada', 'Dana', 'Ben', 'Cleo']:
            desk.request(guest)
        return desk

    def test_cancel_releases_one_confirmed_seat(self):
        desk = self.full_desk()
        self.assertTrue(desk.cancel('Ada'))
        self.assertEqual(desk.confirmed, ['Dana'])
        self.assertEqual(desk.waiting, ['Ben', 'Cleo'])

    def test_unknown_cancellation_leaves_state_unchanged(self):
        desk = self.full_desk()
        self.assertFalse(desk.cancel('Unknown'))
        self.assertEqual(desk.confirmed, ['Ada', 'Dana'])
        self.assertEqual(desk.waiting, ['Ben', 'Cleo'])

    def test_full_service_does_not_promote(self):
        desk = self.full_desk()
        self.assertIsNone(desk.promote_next())
        self.assertEqual(desk.confirmed, ['Ada', 'Dana'])
        self.assertEqual(desk.waiting, ['Ben', 'Cleo'])

    def test_empty_waitlist_does_not_promote(self):
        desk = ReservationDesk(2)
        self.assertIsNone(desk.promote_next())
        self.assertEqual(desk.confirmed, [])
        self.assertEqual(desk.waiting, [])

    def test_first_promotion_confirms_oldest_waiter(self):
        desk = self.full_desk()
        desk.cancel('Ada')
        self.assertEqual(desk.promote_next(), 'Ben')
        self.assertEqual(desk.confirmed, ['Dana', 'Ben'])
        # The old test missed the postcondition on the waiting queue.

    def test_public_command_rejects_unknown_action(self):
        process = subprocess.run([sys.executable, '-m', 'kitchen.app'],
            input=json.dumps({'capacity': 1, 'guests': [], 'actions': [{'op': 'erase'}]}),
            capture_output=True, text=True)
        self.assertEqual(process.returncode, 2)
        self.assertIn('action op must be cancel or promote', json.loads(process.stderr)['error'])


if __name__ == '__main__':
    unittest.main()
