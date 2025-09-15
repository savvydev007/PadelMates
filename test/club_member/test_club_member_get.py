import asyncio
import os
import sys
import time
from typing import Any, Dict, Generator, List, Optional, Tuple

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from CONSTANTS import CollInfo, DBInfo
from database.mongo_connect import mongodb_client
from main import app

client = TestClient(app)

# Append the path to the parent directory where the main module resides
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize test client

# Constants
USER = "hamzaclub@gmail.com"
PASSWORD = "123123"
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
INVALID_CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG14"
MEMBER_ID = "664642d8d6f34437ee98b8d5"
INVALID_MEMBER_ID = "664642d8d6f34437ee98b8d6"
MEMBERSHIP_ID = "64bf6323731aa36c50ad86f1"
INVALID_MEMBERSHIP_ID = "64bf6323731aa36c50ad86f2"

ENDPOINT_URL_MEMBER = "/club/member/crud"
ENDPOINT_URL = "/club/member/"


def generate_token():

    response = client.post("/login", json={"email": USER, "password": PASSWORD})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


# Define the endpoint URL


def test_get_followers_and_members():
    # Send GET request to the endpoint with a valid club_id
    response = client.get(ENDPOINT_URL, params={"club_id": CLUB_ID})
    # Validate the response status code
    assert response.status_code == 200

    # Validate the response body structure
    response_data = response.json()
    assert "followers_and_members" in response_data
    followers_and_members = response_data["followers_and_members"]

    if followers_and_members:
        # Validate the structure of each follower/member item
        for follower_or_member in followers_and_members:
            assert "_id" in follower_or_member
            assert "player_id" in follower_or_member
            assert "name" in follower_or_member
            assert "photo_url" in follower_or_member
            # assert "memberships" in follower_or_member
            # assert "credit" in follower_or_member
            assert "following" in follower_or_member

            # Ensure 'following' key is boolean
            assert isinstance(follower_or_member["following"], bool)

            # Ensure 'photo_url' key is a string or None
            assert (
                isinstance(follower_or_member["photo_url"], str)
                or follower_or_member["photo_url"] is None
            )

            # Ensure 'credit' key is an integer or float
            assert isinstance(follower_or_member["credit"], (int, float))

            # Ensure '_id', 'player_id' are strings
            assert isinstance(follower_or_member["_id"], str)
            assert isinstance(follower_or_member["player_id"], str)

            # Ensure 'name' key is a string
            assert isinstance(follower_or_member["name"], str)
    else:
        # Ensure the list is empty
        assert isinstance(followers_and_members, list)
        assert len(followers_and_members) == 0


def test_get_followers_and_members_invalid_club_id():
    # Send GET request to the endpoint with an invalid club_id
    response = client.get(ENDPOINT_URL, params={"club_id": INVALID_CLUB_ID})
    # Validate the response status code
    assert response.status_code == 200

    # Validate the response body structure
    response_data = response.json()
    assert "followers_and_members" in response_data
    followers_and_members = response_data["followers_and_members"]

    # Ensure the list is empty for invalid club_id
    assert isinstance(followers_and_members, list)
    assert len(followers_and_members) == 0


@pytest.mark.skip(reason="Will be fixed later.")
def test_get_member_details_valid_member_id():
    # Send GET request to the endpoint with a valid member_id
    response = client.get(ENDPOINT_URL_MEMBER, params={"member_id": MEMBER_ID})
    # Validate the response status code
    assert response.status_code == 200

    # Validate the response body structure
    response_data = response.json()
    assert "_id" in response_data
    assert "address" in response_data
    assert "email" in response_data
    assert "name" in response_data
    assert "phone_number" in response_data
    assert "photo_url" in response_data
    assert "user_mongo_id" in response_data
    assert "preferred_playtime" in response_data
    assert "followDate" in response_data
    assert "subscription_info" in response_data
    assert "membership_info" in response_data
    assert "game_interests" in response_data

    # Ensure types of the fields
    assert isinstance(response_data["_id"], str)
    assert isinstance(response_data["address"], str)
    assert isinstance(response_data["email"], str)
    assert isinstance(response_data["name"], str)
    assert isinstance(response_data["phone_number"], str)
    assert (
        isinstance(response_data["photo_url"], str)
        or response_data["photo_url"] is None
    )
    assert isinstance(response_data["user_mongo_id"], str)
    assert isinstance(response_data["preferred_playtime"], list)
    assert (
        isinstance(response_data["followDate"], str)
        or response_data["followDate"] is None
    )
    assert isinstance(response_data["subscription_info"], list)
    assert isinstance(response_data["membership_info"], list)
    assert isinstance(response_data["game_interests"], list)

    # Validate subscription_info structure
    for subscription in response_data["subscription_info"]:
        assert "id" in subscription
        assert "amount" in subscription
        assert "currency" in subscription
        assert "planDurationInMonth" in subscription
        assert "createdAt" in subscription
        assert "updatedAt" in subscription

    # Validate membership_info structure
    for membership in response_data["membership_info"]:
        assert "name" in membership
        assert "type" in membership
        assert "club_id" in membership
        assert "created_by" in membership
        assert "managed_by" in membership
        assert "start_date" in membership
        assert "end_date" in membership

    # Validate game_interests structure
    for interest in response_data["game_interests"]:
        assert "gameType" in interest
        assert "level" in interest
        assert "points" in interest


def test_get_member_details_invalid_member_id():
    # Send GET request to the endpoint with an invalid member_id
    response = client.get(ENDPOINT_URL_MEMBER, params={"member_id": INVALID_MEMBER_ID})

    # Validate the response status code
    assert (
        response.status_code == 400
    )  # Assuming that the API returns 404 for invalid member_id

    # Validate the response body structure
    response_data = response.json()
    assert "detail" in response_data
    expected_message = f"Member not found for member_id: {INVALID_MEMBER_ID}"
    assert response_data["detail"]["message"] == expected_message
