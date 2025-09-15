"""
Get APIs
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
USER = "edward.elric@gmail.com"
PASSWORD = "password"
USER_ID = "B4uEFjXmoocZqcxiyq2gnQ9X3u72"
USER_TYPE = "PLAYER"
# -Mandatory Query parameters
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
COURT_ID = "649944d975751c2b7f1f321e"
START_DATETIME = 1681840800000
END_DATETIME = 1681927199000
# Get All Bookings By Player
GET_ALL_BOOKINGS_BY_PLAYER = "/player/player_booking/"
expected_response_slot_avaliable = {"is_slot_available": True}


def generate_token():
    user = USER
    password = PASSWORD
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    token = response.json()["user"]["jwt"]
    return token


@pytest.mark.parametrize("url", ["/player/player_booking/"])
def test_player_booking_crud(url):
    token = generate_token()
    headers = {"accept": "application/json", "Authorization": f"Bearer {token}"}

    # Get All Bookings By Player
    response_get_all_bookings_by_player = client.get(
        url=f"{GET_ALL_BOOKINGS_BY_PLAYER}?player_id=KOQWExPRWlfr49VydoDHR1L4JHE2",
        headers=headers,
    )
    assert response_get_all_bookings_by_player.status_code == 200
    assert (
        response_get_all_bookings_by_player.headers["Content-Type"]
        == "application/json"
    )

    # Court Slot Available
    response_get_player_booking_slot = client.get(
        url=f"player/player_booking/slot_available?club_id={CLUB_ID}&court_id={COURT_ID}&start_datetime={START_DATETIME}&end_datetime={END_DATETIME}",
        headers=headers,
    )
    assert response_get_player_booking_slot.status_code == 200
    assert (
        response_get_player_booking_slot.headers["Content-Type"] == "application/json"
    )
    assert response_get_player_booking_slot.json() == expected_response_slot_avaliable
