"""
Create Update Delete Membership
"""
import os
import sys

import pytest
from fastapi.testclient import TestClient

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from main import app

# Append the path to the parent directory where the main module resides
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize test client
client = TestClient(app)

# Constants
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
MEMBERSHIP_CRUD_ENDPOINT = "/club/membership/crud"
START_DATE = 1630454400000  # Example start date timestamp
END_DATE = 2976955212262  # Example end date timestamp
MEMBERSHIP_DISCOUNT = 100  # Example membership discount percentage
SLOT_ID_NULL = "null"  # Placeholder for slot ID
INVITE_LIST = ["player@email.com"]  # Example invite list
MEMBERSHIP_PRICE = 11111  # Example membership price
MEMBERSHIP_INFORMATION = (
    "This is a Private membership"  # Example membership information
)
MEMBERSHIP_PERIOD = "Monthly"  # Example membership period
TYPE = "Private"
MEMBERSHIP_NAME = "Alpha 7"
global_membership_id = None


def generate_token():
    user = "hamzaclub@gmail.com"
    password = 123123
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


# Test data
# Update the membership data payload
MEMBERSHIP_DATA = {
    "club_id": CLUB_ID,
    "type": "Private",  # Updated type
    "name": "Alpha Century 11",  # Updated name
    "start_date": 1630454400000,
    "end_date": 1830454400000,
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
    "member_list": [
        {
            "id": "KOQWExPRWlfr49VydoDHR1L4JHE2",
            "start_datetime": 1630454400000,
            "end_datetime": 1820454400000,
            "subscription_id": None,
        },
        {
            "id": "jOX4Dz7Vsddh0z0b7NhqZ2J6zNi2",
            "start_datetime": 1632454400000,
            "end_datetime": 1830454400000,
        },
        {
            "id": "DrvRkusXTbhX4pR8V8FIFJRi0mj1",
            "start_datetime": 1630454400000,
            "end_datetime": 1830454400000,
        },
    ],
    "invite_list": ["player@email.com"],
}

# Define the request payload for updating membership
UPDATE_PAYLOAD = {
    "type": "Private",
    "name": "Alpha Century",
    "managed_by": "6437e4de69fff3f7b2049383",
    "start_date": 1630454400000,
    "end_date": 1830454400000,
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
                    "status": True,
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
                    "status": True,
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
    "member_list": [
        {
            "id": "KOQWExPRWlfr49VydoDHR1L4JHE2",
            "start_datetime": 1631454400000,
            "end_datetime": 1819454400000,
        },
        {
            "id": "jOX4Dz7Vsddh0z0b7NhqZ2J6zNi2",
            "start_datetime": 1640454400000,
            "end_datetime": 1818454400000,
        },
        {
            "id": "DrvRkusXTbhX4pR8V8FIFJRi0mj1",
            "start_datetime": 1650454400000,
            "end_datetime": 1820454400000,
        },
        {
            "id": "LNNK04X34naCozya5h07DUri98D2",
            "start_datetime": 1650454400000,
            "end_datetime": 1820454400000,
        },
    ],
    "invite_list": ["player@email.com"],
}
PLAYER_LIST_TO_UPDATE = [
    "KOQWExPRWlfr49VydoDHR1L4JHE2",
    "jOX4Dz7Vsddh0z0b7NhqZ2J6zNi2",
    "DrvRkusXTbhX4pR8V8FIFJRi0mj1",
]
NEW_PLAYER = ["LNNK04X34naCozya5h07DUri98D2"]


def player_exists(PLAYER_LIST, membership_id, club_id=CLUB_ID):
    existing_players = set()  # Use a set to avoid duplicate player IDs
    if PLAYER_LIST:
        for member in PLAYER_LIST:
            player_query = {
                "club_id": club_id,
                "player_id": member,
                "memberships.membership_id": membership_id,
            }
            projection = {"memberships.membership_id": 1}
            cursor = mongodb_client[DBInfo.database][CollInfo.followers].find(
                player_query, projection
            )
            existing_player = list(cursor)
            if existing_player:
                # Iterating over memberships to find the matching membership_id
                for doc in existing_player[0]["memberships"]:
                    if doc["membership_id"] == membership_id:
                        existing_players.add(
                            member
                        )  # Add the player_id to existing_players set
    return list(existing_players)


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

    # # Get membership
    get_url = f"club/membership/member?membership_id={membership_id}"
    get_membership_response = client.get(get_url)
    existing_plyers_list = player_exists(
        PLAYER_LIST=PLAYER_LIST_TO_UPDATE, membership_id=membership_id, club_id=CLUB_ID
    )
    assert sorted(existing_plyers_list) == sorted(PLAYER_LIST_TO_UPDATE)
    assert get_membership_response.status_code == 200
    assert get_membership_response.headers["Content-Type"] == "application/json"

    # # Update membership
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
    INSERTED_NEW_PLAYER = player_exists(
        PLAYER_LIST=NEW_PLAYER, membership_id=membership_id, club_id=CLUB_ID
    )
    assert INSERTED_NEW_PLAYER == NEW_PLAYER
    # Delete membership
    delete_url = (
        f"{MEMBERSHIP_CRUD_ENDPOINT}?club_id={CLUB_ID}&membership_id={membership_id}"
    )
    delete_response = client.delete(delete_url, headers=headers)

    assert delete_response.headers["Content-Type"] == "application/json"
    assert delete_response.json()["status_code"] == 200
    assert delete_response.json()["success"] is True
    assert "Membership deleted successfully" in delete_response.json()["message"]
