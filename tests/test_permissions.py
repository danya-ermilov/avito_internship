from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _create_room_and_slot(client, admin_token):
    target_date = (datetime.now(UTC) + timedelta(days=1)).date()
    weekday = target_date.isoweekday()

    room_res = client.post(
        "/rooms/create",
        json={"name": f"Room-{uuid4()}", "description": "Test", "capacity": 5},
        headers=_auth(admin_token),
    )
    assert room_res.status_code == 201, room_res.text
    room_id = room_res.json()["room"]["id"]

    schedule_res = client.post(
        f"/rooms/{room_id}/schedule/create",
        json={
            "roomId": room_id,
            "daysOfWeek": [weekday],
            "startTime": "09:00",
            "endTime": "10:00",
        },
        headers=_auth(admin_token),
    )
    assert schedule_res.status_code in (200, 201), schedule_res.text

    slots_res = client.get(
        f"/rooms/{room_id}/slots/list",
        params={"date": target_date.isoformat()},
        headers=_auth(admin_token),
    )
    assert slots_res.status_code == 200, slots_res.text

    slots = slots_res.json().get("slots", [])
    assert slots, slots_res.text
    return room_id, slots[0]["id"]


@pytest.mark.parametrize(
    "method,path,body,token_fixture,expected_status",
    [
        ("post", "/rooms/create", {"name": f"Room-{uuid4()}"}, "user_token", 403),
        (
            "post",
            "/rooms/{room_id}/schedule/create",
            {"roomId": str(uuid4()), "daysOfWeek": [1, 2, 3, 4, 5], "startTime": "09:00", "endTime": "18:00"},
            "user_token",
            403,
        ),
        ("get", "/bookings/list", None, "user_token", 403),
        ("post", "/bookings/create", {"slotId": str(uuid4())}, "admin_token", 403),
        ("get", "/bookings/my", None, "admin_token", 403),
    ],
)
def test_role_access_matrix(client, request, method, path, body, token_fixture, expected_status, admin_token, user_token):
    token = request.getfixturevalue(token_fixture)
    headers = _auth(token)

    url = path
    if "{room_id}" in path:
        room_id, _ = _create_room_and_slot(client, admin_token)
        url = path.format(room_id=room_id)

    if method == "post":
        res = client.post(url, json=body or {}, headers=headers)
    else:
        res = client.get(url, headers=headers)

    assert res.status_code == expected_status, res.text


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("get", "/bookings/list", None),
        ("post", "/rooms/create", {"name": "X"}),
        ("get", "/bookings/my", None),
        ("post", "/bookings/create", {"slotId": str(uuid4())}),
    ],
)
def test_protected_endpoints_require_auth(client, method, path, body):
    if method == "post":
        res = client.post(path, json=body or {})
    else:
        res = client.get(path)
    assert res.status_code == 401, res.text


def test_user_cannot_cancel_others_booking(client, admin_token, user_token):
    _, slot_id = _create_room_and_slot(client, admin_token)

    booking_res = client.post(
        "/bookings/create",
        json={"slotId": slot_id},
        headers=_auth(user_token),
    )
    assert booking_res.status_code == 201, booking_res.text
    booking_id = booking_res.json()["booking"]["id"]

    other_email = f"other-{uuid4()}@example.com"
    register_res = client.post(
        "/register",
        json={"email": other_email, "password": "password123", "role": "user"},
    )
    assert register_res.status_code in (200, 201), register_res.text

    login_res = client.post(
        "/login",
        json={"email": other_email, "password": "password123"},
    )
    assert login_res.status_code == 200, login_res.text
    other_token = login_res.json()["token"]

    forbidden = client.post(
        f"/bookings/{booking_id}/cancel",
        headers=_auth(other_token),
    )
    assert forbidden.status_code == 403, forbidden.text