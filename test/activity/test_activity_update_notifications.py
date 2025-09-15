import os
import sys
from test.helper import (
    create_a_test_booking,
    create_a_test_match,
    create_a_test_tournament,
    create_a_test_training,
    delete_test_activity,
    get_test_bookable_start_end_times,
    get_token,
)

from fastapi.testclient import TestClient

from main import app

# Append the path to the parent directory where the main module resides
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize test client
client = TestClient(app)

# Fetch token before running tests
token = get_token()


# Constants for Activity Endpoint
ACTIVITY_CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
ACTIVITY_RECORD_ID_1 = "66459721c6281cdd354da2cd"
ACTIVITY_CRUD_ENDPOINT = "/home/activity/crud"
ACTIVITY_COURT_ID = "6613ebea95b57ef16a7612da"
ACTIVITY_START_DATETIME, ACTIVITY_END_DATETIME = get_test_bookable_start_end_times(
    120 * 60 * 60
)


CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"


def test_book_court_endpoint():
    # # Constants for Book Court Endpoint

    BOOK_COURT_CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    BOOK_COURT_RESPONSE = create_a_test_booking()
    BOOK_COURT_RECORD_ID = BOOK_COURT_RESPONSE.json()["user"]["book_id"]
    BOOK_COURT_ACTIVITY_ID = BOOK_COURT_RESPONSE.json()["user"]["activity_id"]
    BOOK_COURT_ENDPOINT = "/home/activity/book_court/crud"
    BOOK_COURT_COURT_ID = "6613ebea95b57ef16a7612da"
    (
        BOOK_COURT_START_DATETIME,
        BOOK_COURT_END_DATETIME,
    ) = get_test_bookable_start_end_times()
    # Test data for Book Court Endpoint
    request_data = {
        "activity": "Book Court",
        "category": "player booking",
        "creator_type": "clubs",
        "created_by": BOOK_COURT_CLUB_ID,
        "managed_by": "643121c748f2816e12d77770",
        "total_price": 100,
        "discount": 10,
        "code": "ABC",
        "info": "Test run for creating non recurrent Book Court",
        "court_ids": [BOOK_COURT_COURT_ID],
        "start_datetime": BOOK_COURT_START_DATETIME,
        "stop_datetime": BOOK_COURT_END_DATETIME,
        "recurrent": {"status": False},
    }
    url = f"{BOOK_COURT_ENDPOINT}?activity_records_id={BOOK_COURT_RECORD_ID}&club_id={BOOK_COURT_CLUB_ID}"
    booking_id = BOOK_COURT_RECORD_ID
    activity_id = BOOK_COURT_ACTIVITY_ID

    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    response = client.patch(url, headers=headers, json=request_data)
    delete_test_activity(booking_id, activity_id)
    assert response.headers["Content-Type"] == "application/json"

    if "status_code" in response.json():
        assert response.json()["status_code"] == 200

    if "success" in response.json():
        assert response.json()["success"]
    if "message" in response.json():
        assert response.json()["message"] == "Updated booking successfully."

    if "user" in response.json():
        assert response.json()["user"]["_id"] == CLUB_ID
        assert response.json()["user"]["user_type"] == "CLUB"


def test_match_crud_endpoint():
    # Constants for Match Endpoint
    MATCH_CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    MATCH_RESPONSE = create_a_test_match(30 * 60 * 60)
    MATCH_RECORD_ID = MATCH_RESPONSE.json()["user"]["book_id"]
    MATCH_ACTIVITY_ID = MATCH_RESPONSE.json()["user"]["activity_id"]
    MATCH_CRUD_ENDPOINT = "/home/activity/match/crud"
    MATCH_COURT_ID = "6555c2d3d639e065aef67ce1"

    MATCH_START_DATETIME, MATCH_END_DATETIME = get_test_bookable_start_end_times(
        30 * 60 * 60
    )
    url = f"{MATCH_CRUD_ENDPOINT}?activity_records_id={MATCH_RECORD_ID}&club_id={MATCH_CLUB_ID}"
    # Test data for Match Endpoint
    request_data = {
        "activity": "Match",
        "court_ids": [MATCH_COURT_ID],
        "match_type": "Double",
        "created_by": CLUB_ID,
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "min_level": 1,
        "max_level": 7,
        "total_price": 123,
        "discount": "10",
        "payment": "PAY DIRECT",
        "payment_per_person": 27.675,
        "code": "1111#",
        "group_id": "null",
        "info": "",
        "require_player_level": False,
        "feedback_info": {},
        "start_datetime": MATCH_START_DATETIME,
        "stop_datetime": MATCH_END_DATETIME,
        "cancellation": {
            "cancellation_period": 86400000,
            "auto_cancel_time": 21600000,
            "min_no_player": 0,
        },
        "recurrent": {
            "status": True,
            "end_datetime": 1722643140000,
            "repeat_every": 1,
            "repeat_days": {
                "sat": False,
                "sun": False,
                "mon": True,
                "tue": True,
                "wed": True,
                "thu": True,
                "fri": False,
            },
        },
    }
    booking_id = MATCH_RECORD_ID
    activity_id = MATCH_ACTIVITY_ID

    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    response = client.patch(url, headers=headers, json=request_data)
    delete_test_activity(booking_id, activity_id)
    assert response.headers["Content-Type"] == "application/json"

    if "status_code" in response.json():
        assert response.json()["status_code"] == 200

    if "success" in response.json():
        assert response.json()["success"]
    if "message" in response.json():
        assert response.json()["message"] == "Updated booking successfully."

    if "user" in response.json():
        assert response.json()["user"]["_id"] == CLUB_ID
        assert response.json()["user"]["user_type"] == "CLUB"


def test_tournament_crud_endpoint():

    # Constants for Tournament Endpoint
    TOURNAMENT_RESPONSE = create_a_test_tournament(60 * 60 * 60)
    TOURNAMENT_CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    TOURNAMENT_RECORD_ID = TOURNAMENT_RESPONSE.json()["user"]["book_id"]
    TOURNAMENT_ACTIVITY_ID = TOURNAMENT_RESPONSE.json()["user"]["activity_id"]
    TOURNAMENT_CRUD_ENDPOINT = "/home/activity/tournament/crud"
    TOURNAMENT_COURT_ID = "6613ebea95b57ef16a7612da"
    (
        TOURNAMENT_START_DATETIME,
        TOURNAMENT_END_DATETIME,
    ) = get_test_bookable_start_end_times(60 * 60 * 60)
    # Test data for Tournament Endpoint
    request_data = {
        "activity": "Tournament",
        "court_ids": [TOURNAMENT_COURT_ID],
        "tournament_type": "Americano",
        "creator_type": "clubs",
        "title": "UnitTetsing",
        "created_by": TOURNAMENT_CLUB_ID,
        "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
        "min_level": 1,
        "max_level": 10,
        "no_of_players": 4,
        "member_price": 20,
        "number_of_points": 32,
        "code": "ABC",
        "cancellation": {
            "cancellation_period": 172800000,
            "auto_cancel_time": 43200000,
            "min_no_player": 0,
        },
        "payment": "PAY LATER",
        "payment_per_person": 120,
        "private_tournament": True,
        "description": "This is a Non Recurrent Tournament.",
        "start_datetime": TOURNAMENT_START_DATETIME,
        "stop_datetime": TOURNAMENT_END_DATETIME,
        "recurrent": {"status": False},
    }
    url = f"{TOURNAMENT_CRUD_ENDPOINT}?activity_records_id={TOURNAMENT_RECORD_ID}&club_id={TOURNAMENT_CLUB_ID}"
    booking_id = TOURNAMENT_RECORD_ID
    activity_id = TOURNAMENT_ACTIVITY_ID

    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    response = client.patch(url, headers=headers, json=request_data)
    delete_test_activity(booking_id, activity_id)
    assert response.headers["Content-Type"] == "application/json"

    if "status_code" in response.json():
        assert response.json()["status_code"] == 200

    if "success" in response.json():
        assert response.json()["success"]
    if "message" in response.json():
        assert response.json()["message"] == "Updated booking successfully."

    if "user" in response.json():
        assert response.json()["user"]["_id"] == CLUB_ID
        assert response.json()["user"]["user_type"] == "CLUB"


def test_training_crud_endpoint():
    # Constants for Training Endpoint
    TRAINING_CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    TRAINING_RESPONSE = create_a_test_training(90 * 60 * 60)
    TRAINING_RECORD_ID = TRAINING_RESPONSE.json()["user"]["book_id"]
    TRAINING_ACTIVITY_ID = TRAINING_RESPONSE.json()["user"]["activity_id"]
    TRAINING_CRUD_ENDPOINT = "/home/activity/training/crud"
    TRAINING_COURT_ID = "6613ebea95b57ef16a7612da"
    TRAINING_START_DATETIME, TRAINING_END_DATETIME = get_test_bookable_start_end_times(
        90 * 60 * 60
    )

    url = f"{TRAINING_CRUD_ENDPOINT}?activity_records_id={TRAINING_RECORD_ID}&club_id={TRAINING_CLUB_ID}"
    # Test data for Training Endpoint
    request_data = {
        "activity": "Training",
        "court_ids": [TRAINING_COURT_ID],
        "training_type": "Group",
        "creator_type": "clubs",
        "coach_id": "6593f713ae5bf8c578e9ff18",
        "created_by": TRAINING_CLUB_ID,
        "managed_by": "6431218c4eb075671ee34102",
        "min_level": 1,
        "max_level": 3,
        "no_of_players": 4,
        "code": "ABC",
        "cancellation": {
            "cancellation_period": 172800000,
            "auto_cancel_time": 43200000,
            "min_no_player": 3,
        },
        "payment": "PAY LATER",
        "payment_per_person": 25,
        "member_price": 20,
        "title": "UnitTetsing",
        "description": "Description for training.",
        "group_id": "group_id_64259ec0811c4cb",
        "start_datetime": TRAINING_START_DATETIME,
        "stop_datetime": TRAINING_END_DATETIME,
        "recurrent": {"status": False},
        "hidden": False,
    }
    booking_id = TRAINING_RECORD_ID
    activity_id = TRAINING_ACTIVITY_ID

    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    response = client.patch(url, headers=headers, json=request_data)
    delete_test_activity(booking_id, activity_id)
    assert response.headers["Content-Type"] == "application/json"

    if "status_code" in response.json():
        assert response.json()["status_code"] == 200

    if "success" in response.json():
        assert response.json()["success"]
    if "message" in response.json():
        assert response.json()["message"] == "Updated booking successfully."

    if "user" in response.json():
        assert response.json()["user"]["_id"] == CLUB_ID
        assert response.json()["user"]["user_type"] == "CLUB"
