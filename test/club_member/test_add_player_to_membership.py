import asyncio
import logging
import os
import sys
import time
from typing import Any, Dict, Generator, List, Optional, Tuple

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pymongo import ReturnDocument

from CONSTANTS import CollInfo, DBInfo
from database.mongo_connect import mongodb_client
from main import app

client = TestClient(app)

logging.basicConfig(level=logging.DEBUG)
# Declared test user credentials
USER = "hamzaclub@gmail.com"
PASSWORD = "123123"
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
INVALID_CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG14"
MEMBER_ID = "664642d8d6f34437ee98b8d5"
INVALID_MEMBER_ID = "664642d8d6f34437ee98b8d6"
PUBLIC_MEMBERSHIP_ID = "655965a45c44ad4e1e59bcfd"
INVALID_MEMBERSHIP_ID = "64bf6323731aa36c50ad86f2"
PRIVATE_MEMBERSHIP_ID = "64b7d695d4e0461afc7cc0bc"
ENDPOINT_URL_MEMBER = "/club/member/crud"
ENDPOINT_URL = "/club/member/"
PUBLIC_MEMBERSHIP_START_DATETIME = "1700357530336"
PUBLIC_MEMBERSHIP_END_DATETIME = "2962661538258"
PRIVATE_MEMBERSHIP_START_DATETIME = "1689769577911"
PRIVATE_MEMBERSHIP_END_DATETIME = "1690374377000"
PLAYER_ID = "B4uEFjXmoocZqcxiyq2gnQ9X3u72"


private_membership_already_exist_request_data = {
    "player_id": PLAYER_ID,
    "membership_id": PRIVATE_MEMBERSHIP_ID,
    "membership_type": "Private",
    "start_datetime": PRIVATE_MEMBERSHIP_START_DATETIME,
    "end_datetime": PRIVATE_MEMBERSHIP_END_DATETIME,
    "credit": 0,
    "note": "note",
}

public_membership_already_exist_request_data = {
    "player_id": PLAYER_ID,
    "membership_id": PUBLIC_MEMBERSHIP_ID,
    "membership_type": "Public",
    "start_datetime": PUBLIC_MEMBERSHIP_START_DATETIME,
    "end_datetime": PUBLIC_MEMBERSHIP_END_DATETIME,
    "credit": 0,
    "note": "note",
}


@pytest.fixture
def token():
    # Implement logic to obtain the JWT token
    response = client.post("/login", json={"email": USER, "password": PASSWORD})
    response.raise_for_status()  # Raise an error if the request fails
    data = response.json()
    return data.get("user").get("jwt")


# Define the expected response structure


@pytest.fixture
def remove_existing_membership_record() -> Generator[str, None, None]:
    db = mongodb_client[DBInfo.database][CollInfo.followers]
    # Define the membership_id to be removed
    membership_id = PUBLIC_MEMBERSHIP_ID

    # Fetch the existing document that contains the membership_id
    existing_record = db.find_one({"memberships.membership_id": membership_id})
    logging.debug(f"Existing record before update: {existing_record}")
    if existing_record:
        # Remove the membership from the memberships list
        updated_memberships = [
            membership
            for membership in existing_record["memberships"]
            if membership["membership_id"] != membership_id
        ]
        # Update the document in the database
        updated_record = db.find_one_and_update(
            {"_id": existing_record["_id"]},
            {"$set": {"memberships": updated_memberships}},
            return_document=ReturnDocument.AFTER,
        )
        logging.debug(f"Updated record: {updated_record}")

    yield membership_id


@pytest.fixture
def remove_existing_private_membership_record() -> Generator[str, None, None]:
    db = mongodb_client[DBInfo.database][CollInfo.followers]
    # Define the membership_id to be removed
    membership_id = PRIVATE_MEMBERSHIP_ID

    # Fetch the existing document that contains the membership_id
    existing_record = db.find_one({"memberships.membership_id": membership_id})
    logging.debug(f"Existing record before update: {existing_record}")
    if existing_record:
        # Remove the membership from the memberships list
        updated_memberships = [
            membership
            for membership in existing_record["memberships"]
            if membership["membership_id"] != membership_id
        ]
        # Update the document in the database
        updated_record = db.find_one_and_update(
            {"_id": existing_record["_id"]},
            {"$set": {"memberships": updated_memberships}},
            return_document=ReturnDocument.AFTER,
        )
        logging.debug(f"Updated record: {updated_record}")

    yield membership_id


# Test function to add a player public to a membership
@pytest.mark.skip(reason="Will be fixed later.")
def test_add_player_to_public_membership_by_player(
    token, remove_existing_membership_record
):
    # Get the membership ID to be removed
    membership_id = remove_existing_membership_record

    # Request data
    request_data = {
        "player_id": PLAYER_ID,
        "membership_id": membership_id,
        "membership_type": "Public",
        "start_datetime": PUBLIC_MEMBERSHIP_START_DATETIME,
        "end_datetime": PUBLIC_MEMBERSHIP_END_DATETIME,
        "credit": 0,
        "note": "note",
    }

    # Make a request to the endpoint with the test data
    response = client.post(
        ENDPOINT_URL_MEMBER,
        params={"club_id": CLUB_ID},
        json=request_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200

    # Parse the response JSON
    response_json = response.json()

    # Assert the API status code in the response body is 201 CREATED
    assert response_json["status_code"] == 201

    # Assert the response message and success status
    assert response_json["success"] is True
    assert response_json["message"] == f"Member created successfully: {MEMBER_ID}"

    # Verify the membership was added back correctly
    db = mongodb_client[DBInfo.database][CollInfo.followers]
    updated_record = db.find_one({"memberships.membership_id": membership_id})
    assert updated_record is not None
    memberships = updated_record["memberships"]
    assert any(
        membership["membership_id"] == membership_id for membership in memberships
    )


def test_add_player_to_public_membership_by_player_already_exist(token):
    # Get the membership ID to be removed

    # Request data
    request_data = public_membership_already_exist_request_data

    # Make a request to the endpoint with the test data
    response = client.post(
        ENDPOINT_URL_MEMBER,
        params={"club_id": CLUB_ID},
        json=request_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    # Assert the response message and detail
    response_json = response.json()
    assert "Player is already a member of" in response_json["detail"]["message"]
    assert "path" in response_json["detail"]


@pytest.mark.skip(reason="Will be fixed later.")
def test_add_player_to_private_membership_by_player(
    token, remove_existing_private_membership_record
):
    # Get the membership ID to be removed
    membership_id = remove_existing_private_membership_record
    # Request data
    request_data = {
        "player_id": PLAYER_ID,
        "membership_id": membership_id,
        "membership_type": "Private",
        "start_datetime": PRIVATE_MEMBERSHIP_START_DATETIME,
        "end_datetime": PRIVATE_MEMBERSHIP_END_DATETIME,
        "credit": 0,
        "note": "note",
    }

    # Make a request to the endpoint with the test data
    response = client.post(
        ENDPOINT_URL_MEMBER,
        params={"club_id": CLUB_ID},
        json=request_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200

    # Parse the response JSON
    response_json = response.json()

    # Assert the API status code in the response body is 201 CREATED
    assert response_json["status_code"] == 201

    # Assert the response message and success status
    assert response_json["success"] is True
    assert response_json["message"] == f"Member created successfully: {MEMBER_ID}"

    # Verify the membership was added back correctly
    db = mongodb_client[DBInfo.database][CollInfo.followers]
    updated_record = db.find_one({"memberships.membership_id": membership_id})
    assert updated_record is not None
    memberships = updated_record["memberships"]
    assert any(
        membership["membership_id"] == membership_id for membership in memberships
    )


def test_add_player_to_private_membership_by_player_already_exist(token):
    # Get the membership ID to be removed

    # Request data
    request_data = private_membership_already_exist_request_data

    # Make a request to the endpoint with the test data
    response = client.post(
        ENDPOINT_URL_MEMBER,
        params={"club_id": CLUB_ID},
        json=request_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    # Assert the response message and detail
    response_json = response.json()
    assert "Player is already a member of" in response_json["detail"]["message"]
    assert "path" in response_json["detail"]
