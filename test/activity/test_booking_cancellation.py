import time
from datetime import datetime
from test import client

from bson import ObjectId

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from utils.util import UTC_to_ms

# Constants

CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
PLAYER_ID = "ZG2NfetqwqcJMMgRNyLufplsYV72"
CANCELLATION_TIME = 259200000


def get_token(club=True):
    if club:
        user = "hamzaclub@gmail.com"
        password = "123123"
    else:
        user = "test1-player1@yopmail.com"
        password = "password"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


def create_a_test_booking_without_cancellation():
    token = get_token()
    url = f"/home/activity/book_court/crud?club_id={CLUB_ID}"
    current_time_milliseconds = UTC_to_ms(datetime.now())
    start = current_time_milliseconds
    end = current_time_milliseconds + 20000000
    request_body = {
        "activity": "Book Court",
        "category": "booking",
        "total_price": 123,
        "discount": "0",
        "code": "",
        "info": "TestCancellation",
        "court_ids": ["66558dc859ed139f9ace007a"],
        "start_datetime": start,
        "stop_datetime": end,
        "creator_type": "clubs",
        "created_by": CLUB_ID,
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "seasonId": None,
        "recurrent": {"status": False},
    }
    response = client.post(
        url, json=request_body, headers={"Authorization": f"Bearer {token}"}
    )
    activity_id, booking_id = (
        response.json()["user"]["activity_id"],
        response.json()["user"]["book_id"],
    )
    return activity_id, booking_id, start


def create_a_test_booking_with_cancellation():
    token = get_token()
    url = f"/home/activity/book_court/crud?club_id={CLUB_ID}"
    current_time_milliseconds = UTC_to_ms(datetime.now())
    start = current_time_milliseconds + 252000000
    end = current_time_milliseconds + 255600000
    request_body = {
        "activity": "Book Court",
        "category": "booking",
        "total_price": 123,
        "discount": "0",
        "code": "",
        "info": "TestCancellation",
        "court_ids": ["66558dc859ed139f9ace007a"],
        "start_datetime": start,
        "stop_datetime": end,
        "creator_type": "clubs",
        "created_by": CLUB_ID,
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "seasonId": None,
        "recurrent": {"status": False},
        "cancellation": {"cancellation_period": 259200000},
    }
    response = client.post(
        url, json=request_body, headers={"Authorization": f"Bearer {token}"}
    )
    activity_id, booking_id = (
        response.json()["user"]["activity_id"],
        response.json()["user"]["book_id"],
    )
    return activity_id, booking_id, start


def add_player_to_booking(token, activity_records_id):
    url = f"/home/activity/add_player?activity_records_id={activity_records_id}&club_id={CLUB_ID}&recurring=false"
    token = get_token()
    request_body = {"player_ids": [[PLAYER_ID]]}
    response = client.patch(
        url, json=request_body, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200


def test_delete_booking_cancellation_with_updated_time():
    token = get_token(club=False)
    activity_id, booking_id, start_time = create_a_test_booking_with_cancellation()
    add_player_to_booking(token=token, activity_records_id=booking_id)
    url = f"/player/player_booking/crud?activity_records_id={booking_id}"
    response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
    try:
        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_one(
            {"_id": ObjectId(booking_id)}
        )
        mongodb_client[DBInfo.database][CollInfo.bookings].delete_one(
            {"_id": ObjectId(activity_id)}
        )
    except Exception:
        print("error in delete club bookings")
    response_data = response.json()
    if (start_time - int(time.time() * 1e3)) < 259200000:
        assert response.status_code == 400
        assert (
            response_data["detail"]["message"]
            == f"You CANNOT delete booking within {259200000//3600000} hours of start time OR after the booking has started !!!"
        )
    else:
        assert response.status_code == 200
        assert response_data["success"] is True
        assert (
            response_data["message"]
            == f"Deleted court booking successfully by: {PLAYER_ID}."
        )


def test_delete_booking_cancellation_with_default_time():
    token = get_token(club=False)
    activity_id, booking_id, start_time = create_a_test_booking_without_cancellation()
    add_player_to_booking(token=token, activity_records_id=booking_id)
    url = f"/player/player_booking/crud?activity_records_id={booking_id}"
    response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
    try:
        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_one(
            {"_id": ObjectId(booking_id)}
        )
        mongodb_client[DBInfo.database][CollInfo.bookings].delete_one(
            {"_id": ObjectId(activity_id)}
        )
    except Exception:
        print("error in delete club bookings")

    club_info = mongodb_client[DBInfo.database][CollInfo.clubs].find_one(
        {"_id": CLUB_ID},
        {
            "_id": 0,
            "default_cancellation_time_booking": 1,
        },
    )
    cancellation_period = (
        club_info.get("default_cancellation_time_booking", 21600000)
        if club_info
        else 21600000
    )
    response_data = response.json()
    if (start_time - int(time.time() * 1e3)) < cancellation_period:
        assert response.status_code == 400
        assert (
            response_data["detail"]["message"]
            == f"You CANNOT delete booking within {cancellation_period//3600000} hours of start time OR after the booking has started !!!"
        )
    else:
        assert response.status_code == 200
        assert response_data["success"] is True
        assert (
            response_data["message"]
            == f"Deleted court booking successfully by: {PLAYER_ID}."
        )
