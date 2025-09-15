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
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
# MEMBERSHIP_ID = "66346f98a2cae50be773da7f"
MEMBERSHIP_ID = "65c333b3d85bcd8194210178"  # Its the test_membership_id for multiple_membership for a user
# MEMBERSHIP_ID = "66346f98a2cae50be773da7f"
MEMBERSHIP_ID = "65c333b3d85bcd8194210178"  # Its the test_membership_id for multiple_membership for a user
PLAYER_EMAIL = "mr.wahidali7c@gmail.com"

# Test URLs
GET_ALL_MEMBERSHIP_ENDPOINT = f"/club/membership/?club_id={CLUB_ID}"
INVITE_PLAYER_MEMBERSHIP_ENDPOINT = "/club/membership/invite"
GET_ALL_CLUB_MEMBERS_MEMBERSHIP_ENDPOINT = (
    f"/club/membership/member/?membership_id={MEMBERSHIP_ID}"
)


def generate_token():
    user = "hamzaclub@gmail.com"
    password = 123123
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


@pytest.fixture
def headers():
    token = generate_token()
    return {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }


def test_get_all_membership(headers):
    response = client.get(GET_ALL_MEMBERSHIP_ENDPOINT, headers=headers)
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "application/json"
    assert "memberships" in response.json()
    assert len(response.json()["memberships"]) > 0
    for membership in response.json()["memberships"]:
        assert "_id" in membership
        assert "type" in membership
        assert "name" in membership
        assert "total_members" in membership
        assert "discount" in membership
        assert "created_by" in membership
        assert "hidden" in membership
        assert "sports" in membership
        if membership.get("sports", []):
            for sport in membership["sports"]:
                assert "member_future_booking_days" in sport
                assert "sport_type" in sport
                assert "activities" in sport
                for activity in sport["activities"]:
                    assert "activity_type" in activity
                    assert "discount_percentage" in activity
                    assert "status" in activity


# Todo: We will cover it later (the method or functionality is not in used)
# def test_invite_player_membership(headers):
#     invitation_payload = {
#         "club_id": CLUB_ID,
#         "membership_id": MEMBERSHIP_ID,
#         "player_email": PLAYER_EMAIL,
#     }
#     response = client.post(
#         INVITE_PLAYER_MEMBERSHIP_ENDPOINT, headers=headers, json=invitation_payload
#     )
#     assert response.status_code == 201
#     assert response.headers["Content-Type"] == "application/json"


def test_get_all_club_members_membership(headers):
    response = client.get(GET_ALL_CLUB_MEMBERS_MEMBERSHIP_ENDPOINT, headers=headers)
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "application/json"
    # Add assertions for the response body as per your requirements
