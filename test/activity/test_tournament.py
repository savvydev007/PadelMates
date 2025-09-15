from datetime import datetime
from test import client

import pytest
from bson import ObjectId

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from utils.util import UTC_to_ms


@pytest.fixture(scope="module")
def token():
    user = "hamzaclub@gmail.com"
    password = "123123"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


@pytest.fixture(scope="module")
def booked_tournament(token):
    url = "home/activity/tournament/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13"
    current_time_milliseconds = UTC_to_ms(datetime.now())
    request_body = {
        "activity": "Tournament",
        "court_ids": ["649ab562b77eab7a77ff3f5e"],
        "tournament_type": "Team Americano",
        "creator_type": "clubs",
        "title": "test tournament",
        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "min_level": "1",
        "max_level": "9",
        "require_player_level": True,
        "no_of_players": "4",
        "number_of_rounds": 3,
        "number_of_points": "3",
        "code": "",
        "cancellation": {
            "cancellation_period": 86400000,
            "auto_cancel_time": 21600000,
            "min_no_player": 0,
        },
        "payment": "PAY DIRECT",
        "payment_per_person": 100,
        "private_tournament": False,
        "private_code": "",
        "group_id": "null",
        "description": "test info",
        "start_datetime": current_time_milliseconds + 30000000000,
        "stop_datetime": current_time_milliseconds + 30002000000,
        "recurrent": {"status": False},
    }

    response = client.post(
        url, json=request_body, headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 201
    assert response.json()["success"] is True
    assert response.json()["message"] == "Booked court successfully."
    assert "book_id" in response.json()["user"]
    assert "activity_id" in response.json()["user"]
    return response.json()["user"]["activity_id"], response.json()["user"]["book_id"]


def test_add_player_to_the_tournament(token, booked_tournament):
    activity_id, booking_id = booked_tournament
    url = f"/home/activity/add_player?activity_records_id={booking_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13"
    request_body = {
        "player_ids": [
            ["uuDzqlVBjaVuCUbawZH8G72RRvr1", "NewUserOne"],
            ["6w3AmltMJDTpRTmwkFp5fVZGjjy2", "NewUseTwo"],
        ],
    }
    response = client.patch(
        url, json=request_body, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Players added successfully."
    assert response.json()["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["user_type"] == "CLUB"
    try:
        mongodb_client[DBInfo.database][CollInfo.trainings].delete_one(
            {"_id": ObjectId(activity_id)}
        )
    except Exception:
        print("error in adding players to the tournament")


def test_delete_tournament(token, booked_tournament):
    activity_id, booking_id = booked_tournament
    url = f"/home/activity/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13&activity_records_id={booking_id}&recurrence=false"
    response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Deleted court booking(s) successfully."
    assert response.json()["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["user_type"] == "CLUB"
    try:
        mongodb_client[DBInfo.database][CollInfo.trainings].delete_one(
            {"_id": ObjectId(activity_id)}
        )
    except Exception:
        print("error in delete club bookings")
