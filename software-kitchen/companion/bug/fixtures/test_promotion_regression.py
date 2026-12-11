import json
import subprocess
import sys
import unittest
from kitchen.booking import ReservationDesk


class PromotionRegression(unittest.TestCase):
    def waiting_with_two_vacancies(self, guests=('Ben', 'Cleo')):
        desk = ReservationDesk(2)
        for guest in ('Ada', 'Dana', *guests):
            desk.request(guest)
        desk.cancel('Ada')
        desk.cancel('Dana')
        return desk

    def test_second_promotion_uses_next_guest(self):
        desk = self.waiting_with_two_vacancies()
        self.assertEqual(desk.promote_next(), 'Ben')
        self.assertEqual(desk.promote_next(), 'Cleo')
        self.assertEqual(desk.confirmed, ['Ben', 'Cleo'])

    def test_promoted_guest_leaves_waitlist(self):
        desk = self.waiting_with_two_vacancies()
        desk.promote_next()
        self.assertEqual(desk.waiting, ['Cleo'])

    def test_drained_queue_cannot_promote_same_guest_again(self):
        desk = self.waiting_with_two_vacancies(('Ben',))
        self.assertEqual(desk.promote_next(), 'Ben')
        self.assertIsNone(desk.promote_next())
        self.assertEqual(desk.confirmed, ['Ben'])
        self.assertEqual(desk.waiting, [])

    def test_public_command_preserves_fifo(self):
        payload = {'capacity': 2, 'guests': ['Ada', 'Dana', 'Ben', 'Cleo'],
                   'actions': [{'op': 'cancel', 'guest': 'Ada'},
                               {'op': 'cancel', 'guest': 'Dana'},
                               {'op': 'promote'}, {'op': 'promote'}]}
        process = subprocess.run([sys.executable, '-m', 'kitchen.app'],
            input=json.dumps(payload), capture_output=True, text=True, check=True)
        result = json.loads(process.stdout)
        self.assertEqual(result['confirmed'], ['Ben', 'Cleo'])
        self.assertEqual(result['waiting'], [])
        self.assertEqual([r['guest'] for r in result['actions'] if r['op'] == 'promote'],
                         ['Ben', 'Cleo'])


if __name__ == '__main__':
    unittest.main()
