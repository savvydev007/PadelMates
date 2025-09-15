import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

# Declared test user credentials
TEST_USER_EMAIL = "hamzaclub@gmail.com"
TEST_USER_PASSWORD = "123123"
CLUB_ID = "09SBWDk9fAPsy7dC0dljXFJiCJW2"
START_DATETIME = 1714179600000
END_DATETIME = 1714262340000
EXCLUDE_14_DAYS = False


@pytest.fixture
def token():
    # Implement logic to obtain the JWT token
    response = client.post(
        "/login", json={"email": TEST_USER_EMAIL, "password": TEST_USER_PASSWORD}
    )
    response.raise_for_status()  # Raise an error if the request fails
    data = response.json()
    return data.get("user").get("jwt")


def test_get_all_courts_slot_prices(token):
    # Make a request to the endpoint with test data
    response = client.get(
        "/player/player_booking/all_courts_slot_prices",
        params={
            "club_id": CLUB_ID,
            "start_datetime": START_DATETIME,
            "end_datetime": END_DATETIME,
            "exclude_14_days": EXCLUDE_14_DAYS,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    # Assert that the status code is 200 OK
    assert response.status_code == 200

    response_json = response.json()
    assert isinstance(response_json, list)  # Check if response is a list

    expected_keys = [
        "_id",
        "name",
        "sport_type",
        "future_booking_days",
        "max_space_inbetween_bookings",
        "slot_min_distance",
        "slot_duration",
        "sport",
        "indoor",
        "double",
        "club_only",
        "payment_methods",
        "available_slots",
    ]

    # Assert that each item in the response has the expected keys
    for item in response_json:
        assert all(key in item for key in expected_keys)

        # Assert the structure of available_slots
        assert isinstance(item["available_slots"], list)
        for slot in item["available_slots"]:
            assert "slot_id" in slot
            assert "price" in slot
            assert "interval_prices" in slot
            assert isinstance(slot["interval_prices"], list)
            for interval_price in slot["interval_prices"]:
                assert "duration" in interval_price
                assert "price" in interval_price
