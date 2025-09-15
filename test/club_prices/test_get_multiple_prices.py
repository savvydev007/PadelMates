import asyncio
from typing import List

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from CONSTANTS import CollInfo, DBInfo
from database.mongo_connect import mongodb_client
from main import app

client = TestClient(app)

# Declared test user credentials
TEST_USER_EMAIL = "hamzaclub@gmail.com"
TEST_USER_PASSWORD = "123123"
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
PRICE_LIST_ID = "6630b0b6023bb61f15db0332"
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


async def delete_multiple_prices_in_db(price_ids: List[str], logged_in_user=None):
    """Delete multiple price documents from the database.

    Args:
        price_ids (List[str]): List of price document IDs to delete.
        logged_in_user: User information for event logging.

    Returns:
        DeleteResult: A MongoDB DeleteResult object.
    """

    try:
        # Connect to the MongoDB database

        collection = mongodb_client[DBInfo.database][CollInfo.prices]
        # Convert price_ids to ObjectId
        object_ids = [ObjectId(price_id) for price_id in price_ids]

        # Perform the deletion
        result = collection.delete_many({"_id": {"$in": object_ids}})
        return result

    except Exception as e:
        print(f"Error deleting multiple prices: {e}")


def test_get_multiple_prices_response_structure(token):
    # Make a request to the endpoint with test data
    response = client.get(
        "/club/price/multiple_prices",
        params={"club_id": CLUB_ID, "price_list_id": PRICE_LIST_ID},
        headers={"Authorization": f"Bearer {token}"},
    )
    # Assert that the status code is 200 OK
    assert response.status_code == 200

    # Assert the overall structure of the response
    response_json = response.json()
    assert "club_id" in response_json
    assert "price_list_id" in response_json
    assert "prices" in response_json
    assert isinstance(response_json["prices"], list)
    assert (
        len(response_json["prices"]) >= 0
    )  # Assuming there are more than zero courts in the response

    # Assert the structure of each court, slot, and interval price in the response
    for court in response_json["prices"]:
        assert "court_id" in court
        assert "court_name" in court
        assert "slots" in court
        assert isinstance(court["slots"], list)
        for slot in court["slots"]:
            assert "slot_id" in slot
            assert "price" in slot
            assert "amount" in slot
            assert "interval_prices" in slot
            assert isinstance(slot["interval_prices"], list)
            for interval_price in slot["interval_prices"]:
                assert "duration" in interval_price
                assert "price" in interval_price


@pytest.mark.asyncio
def test_post_multiple_prices_response_structure(token):
    # Make a request to GET endpoint to fetch data
    get_response = client.get(
        "/club/price/multiple_prices",
        params={"club_id": CLUB_ID, "price_list_id": PRICE_LIST_ID},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_response.status_code == 200
    get_response_json = get_response.json()

    response = client.post(
        "/club/price/multiple_prices",
        json=get_response_json,  # Send the entire GET response JSON
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    created_price_ids = response.json().get("user", {}).get("price_ids", [])
    assert created_price_ids  # Ensure that price IDs are received
    # cleanup_objects.extend(created_price_ids)  # Add the created price IDs to the cleanup list
    deletion_result = asyncio.run(delete_multiple_prices_in_db(created_price_ids))
    assert deletion_result.deleted_count == len(
        created_price_ids
    ), "Unexpected number of prices deleted"


@pytest.mark.asyncio
def test_patch_multiple_prices_response_structure(token):
    # Make a request to GET endpoint to fetch data
    get_response = client.get(
        "/club/price/multiple_prices",
        params={"club_id": CLUB_ID, "price_list_id": PRICE_LIST_ID},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_response.status_code == 200
    get_response_json = get_response.json()

    response = client.patch(
        "/club/price/multiple_prices",
        json=get_response_json,  # Send the entire GET response JSON
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    updated_price_ids = response.json().get("user", {}).get("price_ids", [])
    assert updated_price_ids
