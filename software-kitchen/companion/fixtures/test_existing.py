import unittest
from kitchen.booking import ReservationDesk


class ExistingBehavior(unittest.TestCase):
    def test_available_seat_is_confirmed(self):
        desk = ReservationDesk(2)
        result = desk.request('Ada')
        self.assertEqual((result.status, result.position), ('CONFIRMED', None))
        self.assertEqual(desk.confirmed, ['Ada'])

    def test_guest_names_are_trimmed(self):
        desk = ReservationDesk(1)
        desk.request('  Ada  ')
        self.assertEqual(desk.confirmed, ['Ada'])

    def test_blank_guest_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'non-empty name'):
            ReservationDesk(1).request(' ')

    def test_invalid_capacity_is_rejected(self):
        for capacity in (0, -1, True, 1.5, '2'):
            with self.subTest(capacity=capacity):
                with self.assertRaisesRegex(ValueError, 'positive integer'):
                    ReservationDesk(capacity)
