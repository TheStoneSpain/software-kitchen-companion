"""Public entry point: one JSON request in, one JSON result out."""
import json
import sys
from dataclasses import asdict

from kitchen.booking import ReservationDesk


def serve(payload: dict) -> dict:
    desk = ReservationDesk(payload['capacity'])
    bookings = [asdict(desk.request(guest)) for guest in payload['guests']]
    return {'bookings': bookings, 'confirmed': desk.confirmed, 'waiting': desk.waiting}


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict) or not isinstance(payload.get('guests'), list):
            raise ValueError('provide capacity and a guests list')
        result = serve(payload)
    except (ValueError, KeyError, TypeError) as error:
        print(json.dumps({'error': str(error)}), file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
