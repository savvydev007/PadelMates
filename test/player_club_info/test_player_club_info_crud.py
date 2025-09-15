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
PLAYER_ID = "B4uEFjXmoocZqcxiyq2gnQ9X3u72"


@pytest.fixture
def token():
    # Implement logic to obtain the JWT token
    response = client.post("/login", json={"email": USER, "password": PASSWORD})
    response.raise_for_status()  # Raise an error if the request fails
    data = response.json()
    return data.get("user").get("jwt")


def test_get_club_info_for_player(token):
    # Make the GET request
    response = client.get(
        f"/player/player_club_info/crud?club_id={CLUB_ID}&player_id={PLAYER_ID}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Check that the response status code is 200 (OK)
    assert response.status_code == 200

    # Parse the response JSON
    data = response.json()

    # Check the structure and values of the response
    expected_keys = [
        "name",
        "short_name",
        "email",
        "phone_number",
        "photo_url",
        "timezone",
        "currency",
        "address",
        "postal_code",
        "city",
        "state",
        "country",
        "loc",
        "location_id",
        "about_the_hall",
        "organisation_name",
        "organisation_no",
        "contact",
        "email_section",
        "default_future_booking_days",
        "opening_hours",
        "sports_available",
        "number_of_courts",
        "additional_information",
        "permissions",
        "reward_system",
        "payment_methods",
        "_id",
        "following",
        "membership_status",
        "discount",
        "notification",
        "chat_id",
        "club_coin",
        "next_reward_coin",
        "cancellation_fee",
        "split_payment_fee",
        "multi_membership",
    ]

    # Check that each expected key is present in the response
    for key in expected_keys:
        assert key in data, f"Key '{key}' is missing in the response"
