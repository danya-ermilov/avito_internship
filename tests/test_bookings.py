from datetime import date, timedelta
from uuid import uuid4


def create_room_schedule_with_future_slots(client, admin_token):
    room = client.post(
        '/rooms/create',
        json={'name': f'Room-{uuid4()}', 'description': 'test', 'capacity': 4},
        headers={'Authorization': f'Bearer {admin_token}'},
    ).json()['room']
    schedule = client.post(
        f"/rooms/{room['id']}/schedule/create",
        json={'daysOfWeek': [1, 2, 3, 4, 5, 6, 7], 'startTime': '09:00:00', 'endTime': '11:00:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert schedule.status_code == 201
    return room


def first_available_slot_id(client, user_token, room_id):
    d = date.today() + timedelta(days=1)
    res = client.get(f'/rooms/{room_id}/slots/list', params={'date': d.isoformat()}, headers={'Authorization': f'Bearer {user_token}'})
    assert res.status_code == 200
    data = res.json()
    assert data['slots']
    return data['slots'][0]['id']


def test_create_and_cancel_booking_flow(client, admin_token, user_token):
    room = create_room_schedule_with_future_slots(client, admin_token)
    slot_id = first_available_slot_id(client, user_token, room['id'])

    booking = client.post('/bookings/create', json={'slotId': slot_id}, headers={'Authorization': f'Bearer {user_token}'})
    assert booking.status_code == 201
    booking_id = booking.json()['booking']['id']

    my = client.get('/bookings/my', headers={'Authorization': f'Bearer {user_token}'})
    assert my.status_code == 200
    assert any(item['id'] == booking_id for item in my.json()['bookings'])

    cancel = client.post(f'/bookings/{booking_id}/cancel', headers={'Authorization': f'Bearer {user_token}'})
    assert cancel.status_code == 200
    assert cancel.json()['booking']['status'] == 'cancelled'

    cancel_again = client.post(f'/bookings/{booking_id}/cancel', headers={'Authorization': f'Bearer {user_token}'})
    assert cancel_again.status_code == 200
    assert cancel_again.json()['booking']['status'] == 'cancelled'


def test_cannot_double_book_same_slot(client, admin_token, user_token):
    room = create_room_schedule_with_future_slots(client, admin_token)
    slot_id = first_available_slot_id(client, user_token, room['id'])
    res1 = client.post('/bookings/create', json={'slotId': slot_id}, headers={'Authorization': f'Bearer {user_token}'})
    assert res1.status_code == 201
    res2 = client.post('/bookings/create', json={'slotId': slot_id}, headers={'Authorization': f'Bearer {user_token}'})
    assert res2.status_code == 409


def test_cannot_book_past_slot(client, admin_token, user_token):
    room = client.post(
        '/rooms/create',
        json={'name': f'Room-{uuid4()}', 'description': 'test', 'capacity': 4},
        headers={'Authorization': f'Bearer {admin_token}'},
    ).json()['room']
    yesterday = date.today() - timedelta(days=1)
    schedule = client.post(
        f"/rooms/{room['id']}/schedule/create",
        json={'daysOfWeek': [1, 2, 3, 4, 5, 6, 7], 'startTime': '09:00:00', 'endTime': '11:00:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert schedule.status_code == 201
    slots = client.get(f"/rooms/{room['id']}/slots/list", params={'date': yesterday.isoformat()}, headers={'Authorization': f'Bearer {user_token}'})
    assert slots.status_code == 200
    assert slots.json()['slots'] == []
