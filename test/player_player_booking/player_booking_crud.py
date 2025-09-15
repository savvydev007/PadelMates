"""
Create Get Player Booking CRUD
"""
import os
import sys

import pytest
from fastapi.testclient import TestClient

from main import app

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize test client
client = TestClient(app)

# Constants
# -User Crediental
USER = "ironman@gmail.com"
PASSWORD = 12341234
USER_ID = "KOQWExPRWlfr49VydoDHR1L4JHE2"
USER_TYPE = "PLAYER"
# -Mandatory Query parameters
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
ACTIVITY_RECORDS_ID = ""
BOOK_ID = ""
# -Optional Query Parameters
TRANSACTION_REQUIRED = False

# Payload Data
PLAYERS = ["jOX4Dz7Vsddh0z0b7NhqZ2J6zNi2", "LNNK04X34naCozya5h07DUri98D2"]
TRANSACTION_ID = "666c28c89d42102ae2085f2b"
COURT_IDS = ["64259ec0811c4cb5dc27538f"]
DISCOUNT_CODE = "ABC123"
TOTAL_PRICE = 100
DISCOUNT = 25
CODE = "1123#"
INFO = "Test Run"
START_DATETIME = 1719430200000
STOP_DATETIME = 1719433800000
PAYMENT_STATUS = "PAYMENT_SUCCESS"
# Request Payloads
POST_DATA = {
    "total_price": TOTAL_PRICE,
    "discount": DISCOUNT,
    "code": CODE,
    "discount_code": DISCOUNT_CODE,
    "info": INFO,
    "transaction_id": TRANSACTION_ID,
    "payment_status": PAYMENT_STATUS,
    "court_ids": COURT_IDS,
    "players": PLAYERS,
    "start_datetime": START_DATETIME,
    "stop_datetime": STOP_DATETIME,
}

expected_deleted_response = {
    "status_code": 201,
    "success": True,
    "message": "Task performed successfully",
    "user": {"_id": "60e6b5b9b9b9b9b9b9b9b9b9"},
}


def generate_token():
    user = USER
    password = PASSWORD
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    token = response.json()["user"]["jwt"]
    return token


@pytest.mark.parametrize("url", ["/player/player_booking/crud"])
def test_player_booking_crud(url):
    token = generate_token()
    headers = {"accept": "application/json", "Authorization": f"Bearer {token}"}
    # Book A Court By Player
    book_response = client.post(
        # url=f"{url}&club_id={CLUB_ID}&transaction_required={TRANSACTION_REQUIRED}",
        url=f"player/player_booking/crud?club_id={CLUB_ID}&transaction_required={TRANSACTION_REQUIRED}",
        headers=headers,
        json=POST_DATA,
    )
    assert book_response.status_code == 201
    BOOK_ID = book_response.json()["user"]["book_id"]
    ACTIVITY_RECORDS_ID = book_response.json()["user"]["activity_id"]
    # Expected Response
    expected_created_response = {
        "status_code": 201,
        "success": True,
        "message": "Booked court successfully by player",
        "user": {
            "_id": USER_ID,
            "user_type": USER_TYPE,
            "club_id": CLUB_ID,
            "booked_by": USER_ID,
            "book_id": BOOK_ID,
            "activity_id": ACTIVITY_RECORDS_ID,
            "door_code": None,
            "transaction_accepted": TRANSACTION_REQUIRED,
            "discount_code_accepted": False,
            "access_code": None,
        },
    }

    assert book_response.headers["Content-Type"] == "application/json"
    assert book_response.status_code == 201
    assert book_response.json() == expected_created_response

    expected_get_response = {
        "activity": "Book Court",
        "category": "player booking",
        "creator_type": "players",
        "created_by": USER_ID,
        "managed_by": None,
        "title": "Book Court by PLAYER: Iron Man",
        "total_price": TOTAL_PRICE,
        "amount": 100,
        "discount": DISCOUNT,
        "code": None,
        "qt_requests": None,
        "info": INFO,
        "payment_status": PAYMENT_STATUS,
        "court_ids": COURT_IDS,
        "start_datetime": START_DATETIME,
        "stop_datetime": STOP_DATETIME,
        "recurrent": {
            "status": False,
            "rule": "",
            "end_datetime": None,
            "repeat_every": None,
            "repeat_days": None,
        },
        "level": None,
        "sub_level": None,
        "divisionId": None,
        "seasonId": None,
        "_id": BOOK_ID,
    }

    get_response = client.get(
        url=f"/player/player_booking/crud?book_id={BOOK_ID}", headers=headers
    )
    assert get_response.status_code == 200
    assert get_response.headers["Content-Type"] == "application/json"
    assert get_response.json() == expected_get_response
