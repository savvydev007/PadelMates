from datetime import datetime

from bson import ObjectId
from fastapi.testclient import TestClient

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from main import app
from utils.util import UTC_to_ms

# Initialize test client
client = TestClient(app)

# Constants
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"


def get_token():
    user = "hamzaclub@gmail.com"
    password = 123123
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


def get_test_bookable_start_end_times(update_time=0):
    current_time_milliseconds = UTC_to_ms(datetime.now())
    return (
        current_time_milliseconds + 300000000000 + update_time,
        current_time_milliseconds + 300020000000 + update_time,
    )


def create_a_test_tournament(update_time=0):
    token = get_token()
    url = f"home/activity/tournament/crud?club_id={CLUB_ID}"
    start, end = get_test_bookable_start_end_times(update_time)
    request_body = {
        "activity": "Tournament",
        "court_ids": ["649ab562b77eab7a77ff3f5e"],
        "tournament_type": "Team Americano",
        "creator_type": "clubs",
        "title": "UnitTesting",
        "created_by": CLUB_ID,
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
        "description": "UnitTesting",
        "start_datetime": start,
        "stop_datetime": end,
        "recurrent": {"status": False},
    }

    response = client.post(
        url, json=request_body, headers={"Authorization": f"Bearer {token}"}
    )
    return response


def create_a_test_training(update_time=0):

    url = f"/home/activity/training/crud?club_id={CLUB_ID}"
    token = get_token()
    start, end = get_test_bookable_start_end_times(update_time)
    request_body = {
        "activity": "Training",
        "court_ids": ["6499850339d71bd6c38d1e08"],
        "training_type": "Group",
        "coach_id": "65a774d98e03153a00bb5644",
        "created_by": CLUB_ID,
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "min_level": "1",
        "max_level": "10",
        "require_player_level": True,
        "no_of_players": "5",
        "code": "",
        "group_id": "",
        "cancellation": {
            "cancellation_period": 86400000,
            "auto_cancel_time": 21600000,
            "min_no_player": 0,
        },
        "payment_per_person": 50,
        "payment": "PAY DIRECT",
        "title": "UnitTesting",
        "description": "test info",
        "start_datetime": start,
        "stop_datetime": end,
        "hidden": False,
        "recurrent": {"status": False},
    }

    response = client.post(
        url, json=request_body, headers={"Authorization": f"Bearer {token}"}
    )

    return response


def create_a_test_booking(update_time=0):
    url = f"/home/activity/book_court/crud?club_id={CLUB_ID}"
    token = get_token()
    start, end = get_test_bookable_start_end_times(update_time)
    request_body = {
        "activity": "Book Court",
        "category": "booking",
        "total_price": 123,
        "discount": "0",
        "code": "",
        "info": "UnitTesting",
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
    return response


def create_a_test_match(update_time=0):
    url = f"/home/activity/match/crud?club_id={CLUB_ID}"
    token = get_token()
    start, end = get_test_bookable_start_end_times(update_time)
    request_body = {
        "activity": "Match",
        "court_ids": ["6555c2d3d639e065aef67ce1"],
        "match_type": "Double",
        "created_by": CLUB_ID,
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "min_level": 1,
        "max_level": 1,
        "total_price": 0,
        "discount": "0",
        "payment": "PAY DIRECT",
        "payment_per_person": 0,
        "code": "",
        "group_id": "null",
        "info": "UnitTesting",
        "require_player_level": False,
        "start_datetime": start,
        "stop_datetime": end,
        "cancellation": {
            "cancellation_period": 86400000,
            "auto_cancel_time": 21600000,
            "min_no_player": 0,
        },
        "recurrent": {"status": False},
    }
    response = client.post(
        url,
        json=request_body,
        headers={"Authorization": f"Bearer {token}"},
    )
    return response


def delete_test_activity(activity_records_id, activity_id):
    token = get_token()
    url = f"/home/activity/crud?club_id={CLUB_ID}&activity_records_id={activity_records_id}&recurrence=false"
    response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
    mongodb_client[DBInfo.database][CollInfo.activity_records].delete_one(
        {"_id": ObjectId(activity_id)}
    )
    return response
