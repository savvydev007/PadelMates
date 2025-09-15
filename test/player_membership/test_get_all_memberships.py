import asyncio
import time
from typing import Any, Dict, Generator, List, Optional, Tuple

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from CONSTANTS import CollInfo, DBInfo
from database.mongo_connect import mongodb_client
from main import app

client = TestClient(app)

# Declared test user credentials
TEST_USER_EMAIL = "edward.elric@gmail.com"
TEST_USER_PASSWORD = "password"
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
PRICE_LIST_ID = "6630b0b6023bb61f15db0332"
SUBSCRIPTION_ID = "6613365618edf1882259659c"
MEMBERSHIP_ID = "65d82ff6f673bd811e23c271"
PLAYER_ID = "B4uEFjXmoocZqcxiyq2gnQ9X3u72"
# START_DATETIME = 1714179600000
# END_DATETIME = 1714262340000
EXCLUDE_14_DAYS = False
DATABASE_NAME = mongodb_client[DBInfo.database]
COLLECTION_INFO = mongodb_client[DBInfo.database][CollInfo.prices]


@pytest.fixture
def token():
    # Implement logic to obtain the JWT token
    response = client.post(
        "/login", json={"email": TEST_USER_EMAIL, "password": TEST_USER_PASSWORD}
    )
    response.raise_for_status()  # Raise an error if the request fails
    data = response.json()
    return data.get("user").get("jwt")


# Define the expected response structure
EXPECTED_RESPONSE_STRUCTURE = {
    "memberships": [
        {
            "_id": str,
            "name": str,
            "type": str,
            "sub_type": str,
            "club_id": str,
            "created_by": str,
            "managed_by": str,
            "product_id": str,
            "price_id": str,
            "start_date": str,
            "end_date": str,
            "player_start_datetime": str,
            "player_end_datetime": str,
            "price": float,
            "period": str,
            "duration": int,
            "usp_1": str,
            "usp_2": str,
            "usp_3": str,
            "usp_4": str,
            "information": str,
            "discount": int,
            "discount_validity": dict,
            "sports": list,
        }
    ]
}


def test_player_membership_endpoint(token):
    # Make a request to the endpoint with the obtained JWT token
    response = client.get(
        "/player/player_membership/?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={"Authorization": f"Bearer {token}"},  # Pass the token in the header
    )

    # Assert the response status code is 200 OK
    assert response.status_code == 200

    # Assert the response structure matches the expected structure
    assert response.json().keys() == EXPECTED_RESPONSE_STRUCTURE.keys()
    assert (
        len(response.json()["memberships"]) > 0
    )  # Ensure there are memberships returned


def test_player_membership_crud_endpoint(token):
    # Make a request to the endpoint with the obtained JWT token
    response = client.get(
        "/player/player_membership/crud",
        headers={"Authorization": f"Bearer {token}"},  # Pass the token in the header
    )

    # Assert the response status code is 200 OK
    assert response.status_code == 200

    # Assert the response structure matches the expected structure
    memberships = response.json()["memberships"]
    assert len(memberships) > 0  # Ensure there are memberships returned
    for membership in memberships:
        # Validate the structure of each membership object
        expected_keys = [
            "_id",
            "name",
            "type",
            "sub_type",
            "club_id",
            "created_by",
            "managed_by",
            "product_id",
            "price_id",
            "start_date",
            "end_date",
            "player_start_datetime",
            "player_end_datetime",
            "price",
            "period",
            "duration",
            "usp_1",
            "usp_2",
            "usp_3",
            "usp_4",
            "information",
            "discount",
            "discount_validity",
            "sports",
            "hidden",
            "club_name",
            "timezone",
            "currency",
            "club_address",
            "club_postal_code",
            "club_city",
            "club_state",
            "club_country",
            "removed",
        ]
        assert all(
            key in membership for key in expected_keys
        ), "Missing keys in membership object"
        # Optionally, you can also validate the data types of the values in the membership object


# Define the test data
request_data = {
    "player_id": PLAYER_ID,
    "birth_date": 123456789,
    "phone_number": 123456789,
    "address": "Calle 123",
    "postal_no": 12345,
    "county": "Barcelona",
    "country": "Spain",
    "club_id": CLUB_ID,
    "membership_id": MEMBERSHIP_ID,
    "following": True,
    "payment_status": "PAYMENT_SUCCESS",
    "next_payment": 1600000000000,
    "subscription_id": SUBSCRIPTION_ID,
}

# Define the expected response
expected_response = {
    "status_code": 201,
    "success": True,
    "message": "Member created successfully: 66558c39b42480ef8c522154",
    "user": {
        "_id": PLAYER_ID,
        "user_type": "PLAYER",
        "member_id": "66558c39b42480ef8c522154",
    },
}


@pytest.fixture
def existing_membership_record() -> Generator[
    Tuple[Optional[ObjectId], List[Dict[str, Any]]], None, None
]:
    # Connect to MongoDB
    db = mongodb_client[DBInfo.database][CollInfo.followers]
    # Define membership_id
    membership_id = ObjectId(MEMBERSHIP_ID)
    # Fetch the existing document
    existing_record = db.find_one({"memberships.membership_id": str(membership_id)})
    # Extract original memberships
    original_memberships: List[Dict[str, Any]] = (
        existing_record["memberships"] if existing_record else []
    )
    # Check if the membership with the specified membership_id exists
    membership_index = None
    if existing_record:
        for i, membership in enumerate(original_memberships):
            if membership["membership_id"] == str(membership_id):
                # Save the index of the target membership
                membership_index = i
                # Set the end_datetime to None for the target membership
                membership["end_datetime"] = None
                break
    if membership_index is not None:
        # Remove the target membership from the original memberships list
        updated_memberships = (
            original_memberships[:membership_index]
            + original_memberships[membership_index + 1 :]
        )
        # Update the document temporarily for the test
        db.update_one(
            {"_id": existing_record["_id"]},
            {"$set": {"memberships": updated_memberships}},
        )
    else:
        updated_memberships = original_memberships
    # Yield control to the test
    yield membership_id, original_memberships
    # Restore the original memberships after the test
    if existing_record:
        db.update_one(
            {"_id": existing_record["_id"]},
            {"$set": {"memberships": original_memberships}},
        )


def test_add_player_to_membership_by_player(existing_membership_record, token):
    membership_id, original_members = existing_membership_record

    # Make a request to the endpoint with the test data
    response = client.post(
        "/player/player_membership/crud",
        json=request_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert the response status code is 200 OK
    assert response.status_code == 200

    # Assert that the player has been added to the membership
    response_json = response.json()
    assert response_json["success"] is True
    assert (
        response_json["message"]
        == f"Member created successfully: {response_json['user']['member_id']}"
    )


@pytest.mark.skip(reason="Its the public membership calling the subscription")
def test_cancel_membership(token):
    # Make a PATCH request to cancel the membership
    response = client.patch(
        f"/player/player_membership/crud?club_id={CLUB_ID}&membership_id={MEMBERSHIP_ID}",
        headers={"Authorization": f"Bearer {token}"},
    )
    # Assert the response status code is 200 OK
    assert response.status_code == 200

    # Assert the response structure
    response_data = response.json()
    assert response_data["status_code"] == 200
    assert response_data["success"] is True
    assert response_data["message"] == "Membership cancelled successfully"

    # Assert the user details in the response
    user_data = response_data["user"]
    assert user_data["_id"] == PLAYER_ID
    assert user_data["user_type"] == "PLAYER"
    assert user_data["followers_id"] == "None"


# Create a TestClient instance
def test_add_membership_already_created(token):
    # Request data for adding a player to a membership

    # Make a request to add a player to a membership
    response = client.post(
        "/player/player_membership/crud",
        json=request_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    # Assert the response status code is 400 Bad Request
    assert response.status_code == 400


def test_cancel_membership_already_canceled(token):
    # Membership cancellation request data
    request_data = {"club_id": CLUB_ID, "membership_id": MEMBERSHIP_ID}

    # Make a request to cancel the membership
    response = client.patch(
        "/player/player_membership/crud",
        params=request_data,  # Pass data as query parameters
        headers={"Authorization": f"Bearer {token}"},
    )
    # Assert the response status code is 400 Bad Request
    assert response.status_code == 400
