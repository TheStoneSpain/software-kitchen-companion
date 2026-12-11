import json
import subprocess
import sys
import unittest
from kitchen.booking import ReservationDesk


class WaitlistFeature(unittest.TestCase):
    def test_full_service_waitlists_guest(self):
        desk = ReservationDesk(1)
        desk.request('Ada')
        result = desk.request('Ben')
        self.assertEqual((result.status, result.position), ('WAITLISTED', 1))

    def test_waitlist_keeps_arrival_order(self):
        desk = ReservationDesk(1)
        desk.request('Ada')
        first = desk.request('Ben')
        second = desk.request('Cleo')
        self.assertEqual((first.position, second.position), (1, 2))
        self.assertEqual(desk.waiting, ['Ben', 'Cleo'])

    def test_waitlist_does_not_consume_a_seat(self):
        desk = ReservationDesk(1)
        desk.request('Ada')
        desk.request('Ben')
        self.assertEqual(desk.confirmed, ['Ada'])
        self.assertEqual(desk.waiting, ['Ben'])

    def test_public_command_returns_waitlisted(self):
        process = subprocess.run(
            [sys.executable, '-m', 'kitchen.app'],
            input=json.dumps({'capacity': 1, 'guests': ['Ada', 'Ben']}),
            text=True, capture_output=True, check=True,
        )
        result = json.loads(process.stdout)
        self.assertEqual(result['bookings'][1], {'status': 'WAITLISTED', 'position': 1})
        self.assertEqual(result['waiting'], ['Ben'])
