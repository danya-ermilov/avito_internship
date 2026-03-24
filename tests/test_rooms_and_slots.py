from datetime import date, timedelta, datetime, timezone
from uuid import uuid4


def create_room_and_schedule(client, admin_token):
    room = client.post(
        '/rooms/create',
        json={'name': f'Room-{uuid4()}', 'description': 'test', 'capacity': 4},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert room.status_code == 201
    room_data = room.json()['room']
    schedule = client.post(
        f"/rooms/{room_data['id']}/schedule/create",
        json={'daysOfWeek': [1, 2, 3, 4, 5, 6, 7], 'startTime': '09:00:00', 'endTime': '11:00:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert schedule.status_code == 201
    return room_data, schedule.json()['schedule']


def test_admin_can_create_room_and_schedule(client, admin_token):
    room, schedule = create_room_and_schedule(client, admin_token)
    assert room['name']
    assert schedule['roomId'] == room['id']
    assert schedule['daysOfWeek'] == [1, 2, 3, 4, 5, 6, 7]


def test_user_can_list_rooms_and_slots(client, admin_token, user_token):
    room, _ = create_room_and_schedule(client, admin_token)
    rooms = client.get('/rooms/list', headers={'Authorization': f'Bearer {user_token}'})
    assert rooms.status_code == 200
    assert isinstance(rooms.json()['rooms'], list)

    slots = client.get(
        f"/rooms/{room['id']}/slots/list",
        params={'date': date.today().isoformat()},
        headers={'Authorization': f'Bearer {user_token}'},
    )
    assert slots.status_code == 200
    assert 'slots' in slots.json()


def test_slots_endpoint_hides_past_slots(client, admin_token, user_token):
    room = client.post(
        '/rooms/create',
        json={'name': f'Room-{uuid4()}', 'description': 'test', 'capacity': 4},
        headers={'Authorization': f'Bearer {admin_token}'},
    ).json()['room']
    today = datetime.now(timezone.utc).date()
    schedule = client.post(
        f"/rooms/{room['id']}/schedule/create",
        json={'daysOfWeek': [today.isoweekday()], 'startTime': '00:00:00', 'endTime': '23:30:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert schedule.status_code == 201
    res = client.get(f"/rooms/{room['id']}/slots/list", params={'date': today.isoformat()}, headers={'Authorization': f'Bearer {user_token}'})
    assert res.status_code == 200
    for slot in res.json()['slots']:
        assert slot['start'] > datetime.now(timezone.utc).isoformat()
