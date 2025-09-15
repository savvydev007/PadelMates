import asyncio
import os
import sys

import pytest
from fastapi.testclient import TestClient

from main import app

# Append the path to the parent directory where the main module resides
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize test client
client = TestClient(app)

# Constants
USER = "hamzaclub@gmail.com"
PASSWORD = "123123"
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
MEMBER_ID = "664642d8d6f34437ee98b8d5"
# PUBLIC_MEMBERSHIP_ID = "64b7d695d4e0461afc7cc0bc"
PUBLIC_MEMBERSHIP_ID = "655965a45c44ad4e1e59bcfd"
INVALID_MEMBERSHIP_ID = "64bf6323731aa36c50ad86f2"
PRIVATE_MEMBERSHIP_ID = "64b7d695d4e0461afc7cc0bc"
DELETE_MEMBER_ENDPOINT = "/club/member/crud"
UPDATE_MEMBER_INFO_START_DATE_TIME = "1700357530336"
UPDATE_MEMBER_INFO_START_DATE_TIME = "2962661538258"


@pytest.fixture
def token():
    # Implement logic to obtain the JWT token
    response = client.post("/login", json={"email": USER, "password": PASSWORD})
    response.raise_for_status()  # Raise an error if the request fails
    data = response.json()
    return data.get("user").get("jwt")


@pytest.mark.skip(reason="Will be fixed later.")
def test_update_player_membership(token):
    club_id = CLUB_ID
    member_id = MEMBER_ID
    # Request data
    request_data = {
        "membership_id": PUBLIC_MEMBERSHIP_ID,
        "start_datetime": 1700357530336,
        "end_datetime": 2962661538258,
        "credit": 0,
        "note": "note",
    }

    # Make the PATCH request
    response = client.patch(
        f"/club/member/crud?club_id={club_id}&member_id={member_id}",
        json=request_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    # Assert the response status code is 200 OK
    assert response.status_code == 200

    # Assert the response message and details
    response_json = response.json()
    assert response_json["status_code"] == 200
    assert response_json["success"] is True
    assert response_json["message"] == f"Updated successfully: {member_id}"
    assert response_json["user"]["_id"] == club_id
    assert response_json["user"]["user_type"] == "CLUB"
