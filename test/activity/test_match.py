from test import client

import pytest
from bson import ObjectId

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


@pytest.fixture
def token():
    user = "hamzaclub@gmail.com"
    password = "123123"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


def book_match(token):

    url = "/home/activity/match/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13"

    request_body = {
        "activity": "Match",
        "court_ids": ["6499850339d71bd6c38d1e08"],
        "match_type": "Double",
        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "min_level": "1",
        "max_level": "3",
        "require_player_level": True,
        "total_price": 100,
        "discount": "15",
        "payment": "PAY DIRECT",
        "payment_per_person": 21.25,
        "code": "",
        "group_id": "null",
        "info": "",
        "start_datetime": 1893492000000,
        "stop_datetime": 1893495600000,
        "recurrent": {"status": False},
        "cancellation": {
            "cancellation_period": 172800000,
            "auto_cancel_time": 43200000,
            "min_no_player": 0,
        },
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


@pytest.mark.skip(reason="Will be fixed later.")
def test_delete_match(token):
    activity_id, booking_id = book_match(token)
    url = f"/home/activity/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13&activity_records_id={booking_id}&recurrence=false"
    response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Deleted court booking(s) successfully."
    assert response.json()["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["user_type"] == "CLUB"
    try:
        mongodb_client[DBInfo.database][CollInfo.matches].delete_one(
            {"_id": ObjectId(activity_id)}
        )
    except Exception:
        print("error in delete club bookings")


def book_match_recurrent(token):
    # Define the request body
    request_body = {
        "activity": "Match",
        "court_ids": ["6499850339d71bd6c38d1e08"],
        "match_type": "Double",
        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "min_level": "1",
        "max_level": "3",
        "total_price": 100,
        "discount": "25",
        "payment": "PAY DIRECT",
        "payment_per_person": 18.75,
        "code": "",
        "group_id": "null",
        "info": "info",
        "start_datetime": 1893488400000,
        "stop_datetime": 1893492000000,
        "cancellation": {
            "cancellation_period": 172800000,
            "auto_cancel_time": 43200000,
            "min_no_player": 0,
        },
        "recurrent": {
            "status": True,
            "end_datetime": 1894924740000,
            "repeat_every": 1,
            "repeat_days": {
                "mon": False,
                "tue": False,
                "wed": True,
                "thu": False,
                "fri": False,
                "sat": False,
                "sun": False,
            },
        },
    }

    # Make the request to the endpoint
    response = client.post(
        "/home/activity/match/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        json=request_body,
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert the response
    assert response.status_code == 201
    assert response.json()["success"] is True
    assert response.json()["message"] == "Booked match successfully."
    # Assert the response status code

    # Assert the response body structure
    assert response.json().keys() == {"status_code", "success", "message", "user"}

    # Assert the content of response.user
    user_info = response.json()["user"]
    assert user_info["club_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert user_info["booked_by"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert user_info["user_type"] == "CLUB"
    assert len(user_info["book_id"]) == 3  # Assuming two bookings were created
    assert len(user_info["activity_id"]) == 3  # Assuming two activities were created
    return user_info["activity_id"], user_info["book_id"]


def test_delete_booking_recurrent(token):
    activity_ids, booking_ids = book_match_recurrent(token)
    url = f"/home/activity/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13&activity_records_id={activity_ids[0]}&recurrence=true"
    response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Deleted court booking(s) successfully."
    assert response.json()["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["user_type"] == "CLUB"
    club_booking_object_ids = [ObjectId(activity_id) for activity_id in booking_ids]
    try:
        mongodb_client[DBInfo.database][CollInfo.matches].delete_many(
            {"_id": {"$in": club_booking_object_ids}}
        )
    except Exception:
        print("error in delete club bookings")
