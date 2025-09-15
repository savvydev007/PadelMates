"""
Create Update Delete Membership
"""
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
MEMBERSHIP_CRUD_ENDPOINT = "/club/membership/crud"
START_DATE = 1714650571511  # Example start date timestamp
END_DATE = 2976955212262  # Example end date timestamp
MEMBERSHIP_DISCOUNT = 100  # Example membership discount percentage
SLOT_ID_NULL = "null"  # Placeholder for slot ID
MEMBER_LIST = ["d8f5ta8d7fx6ad9f67sd9"]  # Example member list
INVITE_LIST = ["player@email.com"]  # Example invite list
MEMBERSHIP_PRICE = 11111  # Example membership price
MEMBERSHIP_INFORMATION = "This is a public membership"  # Example membership information
MEMBERSHIP_PERIOD = "Monthly"  # Example membership period
TYPE = "Public"
MEMBERSHIP_NAME = "NewEra"
INVALID_MEMBERSHIP_ID = "64bf6323731aa36c50ad86f2"


def generate_token():
    user = "hamzaclub@gmail.com"
    password = 123123
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


# Test data
MEMBERSHIP_DATA = {
    "club_id": CLUB_ID,
    "type": TYPE,
    "name": MEMBERSHIP_NAME,
    "start_date": START_DATE,
    "end_date": END_DATE,
    "discount": MEMBERSHIP_DISCOUNT,
    "hidden": False,
    "information": MEMBERSHIP_INFORMATION,
    "managed_by": "",
    "period": MEMBERSHIP_PERIOD,
    "price": MEMBERSHIP_PRICE,
    "sports": [
        {
            "member_future_booking_days": 14,
            "sport_type": "PADEL",
            "activities": [
                {
                    "activity_type": "BOOKING",
                    "discount_percentage": 5,
                    "status": True,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "MATCH",
                    "discount_percentage": 10,
                    "status": True,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TOURNAMENT",
                    "discount_percentage": 10,
                    "status": True,
                    "slot_id": "66337ffee867c3bcfbb16675",
                },
                {
                    "activity_type": "TRAINING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
            ],
        },
        {
            "member_future_booking_days": 14,
            "sport_type": "TENNIS",
            "activities": [
                {
                    "activity_type": "BOOKING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "MATCH",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TOURNAMENT",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TRAINING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
            ],
        },
        {
            "member_future_booking_days": 14,
            "sport_type": "BADMINTON",
            "activities": [
                {
                    "activity_type": "BOOKING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "MATCH",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TOURNAMENT",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TRAINING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
            ],
        },
        {
            "member_future_booking_days": 14,
            "sport_type": "SQUASH",
            "activities": [
                {
                    "activity_type": "BOOKING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "MATCH",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TOURNAMENT",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TRAINING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
            ],
        },
        {
            "member_future_booking_days": 14,
            "sport_type": "PICKLEBALL",
            "activities": [
                {
                    "activity_type": "BOOKING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "MATCH",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TOURNAMENT",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
                {
                    "activity_type": "TRAINING",
                    "discount_percentage": 0,
                    "status": False,
                    "slot_id": SLOT_ID_NULL,
                },
            ],
        },
    ],
    "usp_1": "20% on matches and trainings",
    "usp_2": "Free tshirt and water bottle",
    "usp_3": "20% on matches and trainings",
    "usp_4": "Free tshirt and water bottle",
}

# Define the request payload for updating membership
UPDATE_PAYLOAD = {
    "name": "United Gold",
    "managed_by": "6437e4de69fff3f7b2049383",
    "discount": 25,
    "discount_validity": {
        "booking": {"status": True, "slot_id": "d8f5ta8d7fx6ad9f67sd9"},
        "matches": {"status": True, "slot_id": "d8f5ta8d7fx6ad9f67sd9"},
        "tournaments": {"status": True, "slot_id": "d8f5ta8d7fx6ad9f67sd9"},
        "training": {"status": True, "slot_id": "d8f5ta8d7fx6ad9f67sd9"},
    },
    "sports": [
        {
            "member_future_booking_days": 28,
            "sport_type": "PADEL",
            "activities": [
                {
                    "activity_type": "BOOKING",
                    "discount_percentage": 100,
                    "status": True,
                    "slot_id": "649b76222716373c8941c324",
                },
                {
                    "activity_type": "MATCH",
                    "discount_percentage": 100,
                    "status": False,
                    "slot_id": "649b76222716373c8941c324",
                },
                {
                    "activity_type": "TOURNAMENT",
                    "discount_percentage": 100,
                    "status": True,
                },
                {
                    "activity_type": "TRAINING",
                    "discount_percentage": 100,
                    "status": True,
                },
            ],
        },
        {
            "member_future_booking_days": 25,
            "sport_type": "TENNIS",
            "activities": [
                {
                    "activity_type": "BOOKING",
                    "discount_percentage": 100,
                    "status": True,
                    "slot_id": "649b76222716373c8941c324",
                },
                {
                    "activity_type": "MATCH",
                    "discount_percentage": 100,
                    "status": False,
                    "slot_id": "649b76222716373c8941c324",
                },
                {
                    "activity_type": "TOURNAMENT",
                    "discount_percentage": 100,
                    "status": True,
                },
                {
                    "activity_type": "TRAINING",
                    "discount_percentage": 100,
                    "status": True,
                },
            ],
        },
    ],
    "information": "This is a public membership",
    "price": 100,
    "period": "Monthly",
    "usp_1": "20% on matches and trainings",
    "usp_2": "Free tshirt and water bottle",
    "usp_3": "20% on matches and trainings",
    "usp_4": "Free tshirt and water bottle",
}


@pytest.mark.parametrize("url", [f"{MEMBERSHIP_CRUD_ENDPOINT}?club_id={CLUB_ID}"])
def test_membership_crud_operations(url):
    token = generate_token()
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }

    # Create membership
    create_response = client.post(url, json=MEMBERSHIP_DATA, headers=headers)
    assert create_response.status_code == 201
    assert create_response.headers["Content-Type"] == "application/json"
    create_response_data = create_response.json()
    # Creating expected response data
    expected_create_response_data = {
        "status_code": 201,
        "success": True,
        "message": f"{TYPE} Membership created successfully: {create_response_data['user']['membership_id']}",
        "user": {
            "_id": create_response_data["user"]["_id"],
            "user_type": create_response_data["user"]["user_type"],
            "membership_id": create_response_data["user"]["membership_id"],
        },
    }
    assert create_response_data == expected_create_response_data

    membership_id = create_response_data["user"]["membership_id"]

    # Get membership
    get_url = f"{MEMBERSHIP_CRUD_ENDPOINT}?membership_id={membership_id}"
    get_membership_response = client.get(get_url)

    assert get_membership_response.status_code == 200
    assert get_membership_response.headers["Content-Type"] == "application/json"

    # Update membership
    update_url = (
        f"{MEMBERSHIP_CRUD_ENDPOINT}?club_id={CLUB_ID}&membership_id={membership_id}"
    )
    update_response = client.patch(update_url, headers=headers, json=UPDATE_PAYLOAD)
    assert update_response.status_code == 200
    assert update_response.json()["success"] is True
    assert (
        update_response.json()["message"]
        == f"Membership updated successfully for membership_id: {membership_id}"
    )

    # Delete membership
    delete_url = (
        f"{MEMBERSHIP_CRUD_ENDPOINT}?club_id={CLUB_ID}&membership_id={membership_id}"
    )
    delete_response = client.delete(delete_url, headers=headers)

    assert delete_response.headers["Content-Type"] == "application/json"
    assert delete_response.json()["status_code"] == 200
    assert delete_response.json()["success"] is True
    assert "Membership deleted successfully" in delete_response.json()["message"]

    # Delete membership - Invalid membership ID
    invalid_delete_url = f"{MEMBERSHIP_CRUD_ENDPOINT}?club_id={CLUB_ID}&membership_id={INVALID_MEMBERSHIP_ID}"
    invalid_delete_response = client.delete(invalid_delete_url, headers=headers)
    assert invalid_delete_response.status_code == 400
    assert invalid_delete_response.headers["Content-Type"] == "application/json"
    assert (
        invalid_delete_response.json()["detail"]["message"] == "Membership not found."
    )
