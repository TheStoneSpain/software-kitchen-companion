"""One local service: book guests, then perform explicit cancellation/promotion."""
import json
import sys
from dataclasses import asdict
from kitchen.booking import ReservationDesk


def serve(payload: dict) -> dict:
    desk = ReservationDesk(payload['capacity'])
    bookings = [asdict(desk.request(guest)) for guest in payload['guests']]
    actions = payload.get('actions', [])
    if not isinstance(actions, list):
        raise ValueError('actions must be a list')
    results = []
    for action in actions:
        if not isinstance(action, dict):
            raise ValueError('each action must be an object')
        if action.get('op') == 'cancel':
            results.append({'op': 'cancel', 'cancelled': desk.cancel(action['guest'])})
        elif action.get('op') == 'promote':
            results.append({'op': 'promote', 'guest': desk.promote_next()})
        else:
            raise ValueError('action op must be cancel or promote')
    return {'bookings': bookings, 'actions': results,
            'confirmed': desk.confirmed, 'waiting': desk.waiting}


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
