from unittest.mock import MagicMock, patch

import pytest
from bson.objectid import ObjectId
from fastapi.testclient import TestClient

from CONSTANTS import CollInfo, DBInfo
from internal.activity.activity import fully_paid_check
from main import app


def async_return(result):
    """Utility function to create an async side effect that can accept any arguments."""

    async def wrapper(*args, **kwargs):
        return result

    return wrapper


# Initialize test client
client = TestClient(app)

USER = "hamzaclub@gmail.com"
PASSWORD = "123123"
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
START = 1721037656000
END = 1721039456000


@pytest.fixture
def token():
    # Implement logic to obtain the JWT token
    response = client.post("/login", json={"email": USER, "password": PASSWORD})
    response.raise_for_status()  # Raise an error if the request fails
    data = response.json()
    return data.get("user").get("jwt")


@pytest.mark.asyncio
async def test_fully_paid_check():
    activity_record_id = str(ObjectId())

    with patch("internal.activity.activity.database") as mock_database, patch(
        "internal.activity.activity.mongodb_client"
    ) as mock_mongo_client:
        # Set the asynchronous side effect with capability to accept any arguments
        mock_database.get_join_doc_for_record_and_payment_status = MagicMock(
            side_effect=async_return([])
        )
        mock_mongo_client[DBInfo.database][
            CollInfo.activity_joins
        ].count_documents.return_value = 0

        result = await fully_paid_check(activity_record_id)

        assert (
            result is False
        ), "Expected result to be False when no documents are returned"

    with patch("internal.activity.activity.database") as mock_database, patch(
        "internal.activity.activity.mongodb_client"
    ) as mock_mongo_client:
        # Adjust to handle potential arguments
        mock_database.get_join_doc_for_record_and_payment_status = MagicMock(
            side_effect=async_return([{}])
        )

        result = await fully_paid_check(activity_record_id)

        assert (
            result is False
        ), "Expected result to be False even when documents are returned but criteria not met"


def test_get_activity(token):
    """
    Test the `get_activity` function.

    Args:
        token (str): The authentication token.

    Returns:
        None

    Raises:
        AssertionError: If the response status code is not 200 or if any expected key is missing in the response.

    """
    # Make the GET request
    response = client.get(
        f"/home/activity/?club_id={CLUB_ID}&start={START}&end={END}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Check that the response status code is 200 (OK)
    assert response.status_code == 200

    # Parse the response JSON
    data = response.json().get("activity_records")

    # Check the structure and values of the response
    expected_keys = [
        "_id",
        "club_id",
        "activity_id",
        "activity_type",
        "category",
        "title",
        "court_ids",
        "court_names",
        "start_datetime",
        "end_datetime",
        "current_no_of_players",
        "no_of_players",
        "chat_seen_status",
        "fully_paid",
        "coach_id",
        "split",
        "booking_type",
    ]

    # Check that each expected key is present in the response
    for item in data:
        assert all(key in item for key in expected_keys)
