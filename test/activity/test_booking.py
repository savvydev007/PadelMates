import random
from datetime import datetime, timedelta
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


@pytest.fixture
def player_token():
    user = "seriestest@gmail.com"
    password = "123456789"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


def get_random_start_end_dates():
    """
    A function to generate random start and end dates for booking slots.
    This function does the following:
    - Generates random days and time within a 14-day range.
    - Calculates the random start and end timestamps.

    Returns:
    Tuple[int, int]: A tuple containing the random start timestamp and end timestamp.
    """

    now = datetime.now()
    start_range = now
    end_range = now + timedelta(days=14)
    delta = end_range - start_range

    random_days = random.randint(0, delta.days)
    random_time = random.randint(0, 23 * 60 * 60 + 59 * 60)
    random_start = start_range + timedelta(days=random_days, seconds=random_time)
    random_start = random_start.replace(second=0, microsecond=0)

    random_end = random_start + timedelta(minutes=30)

    return int(random_start.timestamp() * 1000), int(random_end.timestamp() * 1000)


def book_court(token):
    url = "/home/activity/book_court/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13"
    request_body = {
        "activity": "Book Court",
        "category": "booking",
        "total_price": 100,
        "discount": "25",
        "code": "",
        "info": "",
        "court_ids": ["6499850339d71bd6c38d1e08"],
        "start_datetime": 1896076800000,
        "stop_datetime": 1896080400000,
        "creator_type": "clubs",
        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "seasonId": None,
        "recurrent": {"status": False},
    }
    response = client.post(
        url, json=request_body, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201
    assert response.json()["success"] is True
    assert response.json()["message"] == "Booked court successfully."
    assert response.json()["user"]["club_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["booked_by"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["user_type"] == "CLUB"
    assert "book_id" in response.json()["user"]
    assert "activity_id" in response.json()["user"]
    return response.json()["user"]["activity_id"], response.json()["user"]["book_id"]


@pytest.mark.skip(reason="Will be fixed later.")
def test_delete_booking(token):
    activity_id, booking_id = book_court(token)
    url = f"/home/activity/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13&activity_records_id={booking_id}&recurrence=false"
    response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Deleted court booking(s) successfully."
    assert response.json()["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["user_type"] == "CLUB"
    try:
        mongodb_client[DBInfo.database][CollInfo.bookings].delete_one(
            {"_id": ObjectId(activity_id)}
        )
    except Exception:
        print("error in delete club bookings")


def book_court_recurrent(token):
    # Define the request body
    request_body = {
        "activity": "Book Court",
        "category": "booking",
        "total_price": 100,
        "discount": "50",
        "code": "",
        "info": "info test",
        "court_ids": ["6499850339d71bd6c38d1e08"],
        "start_datetime": 1896091200000,
        "stop_datetime": 1896094800000,
        "creator_type": "clubs",
        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "seasonId": None,
        "recurrent": {
            "status": True,
            "end_datetime": 1897430340000,
            "repeat_every": 1,
            "repeat_days": {
                "mon": False,
                "tue": True,
                "wed": False,
                "thu": False,
                "fri": False,
                "sat": False,
                "sun": False,
            },
        },
    }

    # Make the request to the endpoint
    response = client.post(
        "/home/activity/book_court/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        json=request_body,
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert the response status code
    assert response.status_code == 201

    # Assert the response body structure
    assert response.json().keys() == {"status_code", "success", "message", "user"}

    # Assert the content of response.user
    user_info = response.json()["user"]
    assert user_info["club_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert user_info["booked_by"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert user_info["user_type"] == "CLUB"
    assert len(user_info["book_id"]) == 2  # Assuming two bookings were created
    assert len(user_info["activity_id"]) == 2  # Assuming two activities were created
    return user_info["activity_id"], user_info["book_id"]


def test_delete_booking_recurrent(token):
    activity_ids, booking_ids = book_court_recurrent(token)
    url = f"/home/activity/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13&activity_records_id={activity_ids[0]}&recurrence=true"
    response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Deleted court booking(s) successfully."
    assert response.json()["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["user_type"] == "CLUB"
    club_booking_object_ids = [ObjectId(activity_id) for activity_id in booking_ids]
    try:
        mongodb_client[DBInfo.database][CollInfo.bookings].delete_many(
            {"_id": {"$in": club_booking_object_ids}}
        )
    except Exception:
        print("error in delete club bookings")


def test_player_booking_count(player_token):
    """
    Test the count of player bookings.

    This function sends a POST request to the "/player/player_booking/crud" endpoint with the provided player token and request body.
    The request body contains the details of the booking, including the total price, discount, code, discount code, info, transaction ID, payment status, court IDs, players, start datetime, stop datetime, and booking type.

    If the response message is "Time overlap with other activities.", the function recursively calls itself with the same player token.

    The function asserts that the response status code is 201 and that the response data has the expected structure and values.

    Parameters:
        player_token (str): The player token used for authentication.

    Returns:
        None
    """
    start_datetime, stop_datetime = get_random_start_end_dates()
    request_body = {
        "total_price": 100,
        "discount": 25,
        "code": "ABC",
        "discount_code": "ABC123",
        "info": "Test Case Event",
        "transaction_id": "649b219dc709b541b7e68a7b",
        "payment_status": "PAYMENT_SUCCESS",
        "court_ids": ["64259ec0811c4cb5dc27538f"],
        "players": ["pTQWYcMh52MkA39YnVr79lpwXzB2"],
        "start_datetime": start_datetime,
        "stop_datetime": stop_datetime,
        "booking_type": "OPEN_MATCH",
    }

    response = client.post(
        "/player/player_booking/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13&transaction_required=true",
        headers={
            "Authorization": f"Bearer {player_token}",
            "Content-Type": "application/json",
        },
        json=request_body,
    )

    response_data = response.json()
    message = response_data.get("detail", {}).get("message")
    if message == "Time overlap with other activities.":
        test_player_booking_count(player_token)

    assert response.status_code == 201

    assert response_data["success"] is True
    assert response_data["message"] == "Booked court successfully by player"
