"""Reservation desk with cancellation and explicit promotion."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Booking:
    status: str
    position: int | None = None


class ReservationDesk:
    def __init__(self, capacity: int):
        if type(capacity) is not int or capacity < 1:
            raise ValueError('capacity must be a positive integer')
        self.capacity = capacity
        self.confirmed: list[str] = []
        self.waiting: list[str] = []

    def request(self, guest: str) -> Booking:
        if not isinstance(guest, str) or not guest.strip():
            raise ValueError('guest must be a non-empty name')
        guest = guest.strip()
        if len(self.confirmed) < self.capacity:
            self.confirmed.append(guest)
            return Booking('CONFIRMED')
        return self._enqueue(guest)

    def _enqueue(self, guest: str) -> Booking:
        self.waiting.append(guest)
        return Booking('WAITLISTED', len(self.waiting))

    def cancel(self, guest: str) -> bool:
        if not isinstance(guest, str) or not guest.strip():
            raise ValueError('guest must be a non-empty name')
        guest = guest.strip()
        if guest not in self.confirmed:
            return False
        self.confirmed.remove(guest)
        return True

    def promote_next(self) -> str | None:
        if len(self.confirmed) >= self.capacity or not self.waiting:
            return None
        guest = self.waiting.pop(0)
        self.confirmed.append(guest)
        return guest
