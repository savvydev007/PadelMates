"""
DELETE --Remove member from a membership
"""
import asyncio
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
MEMBER_ID = "664642d8d6f34437ee98b8d5"
PUBLIC_MEMBERSHIP_ID = "655965a45c44ad4e1e59bcfd"
MEMBERSHIP_ID = "64b7d695d4e0461afc7cc0bc"
INVALID_MEMBERSHIP_ID = "64bf6323731aa36c50ad86f2"
PRIVATE_MEMBERSHIP_ID = "64b7d695d4e0461afc7cc0bc"
DELETE_MEMBER_ENDPOINT = "/club/member/crud"


@pytest.fixture
def token():
    # Implement logic to obtain the JWT token
    response = client.post("/login", json={"email": USER, "password": PASSWORD})
    response.raise_for_status()  # Raise an error if the request fails
    data = response.json()
    return data.get("user").get("jwt")


@pytest.mark.skip(reason="Will be fixed later.")
def test_remove_member_from_public_membership(token):

    # Define test data
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    # Send DELETE request to remove member from membership
    response = client.delete(
        DELETE_MEMBER_ENDPOINT,
        headers=headers,
        params={
            "club_id": CLUB_ID,
            "member_id": MEMBER_ID,
            "membership_id": PUBLIC_MEMBERSHIP_ID,
        },
    )

    # Validate the response status code
    assert response.status_code == 200

    # Validate the response body
    response_data = response.json()
    assert response_data["success"] is True
    assert response_data["status_code"] == 200
    assert response_data["message"] == f"Member deleted successfully: {MEMBER_ID}"
    assert response_data["user"]["_id"] == CLUB_ID
    assert response_data["user"]["user_type"] == "CLUB"


@pytest.mark.skip(reason="Will be fixed later.")
def test_remove_member_from_private_membership(token):
    # Define endpoint URL

    # Define test data
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    # Send DELETE request to remove member from membership
    response = client.delete(
        DELETE_MEMBER_ENDPOINT,
        headers=headers,
        params={
            "club_id": CLUB_ID,
            "member_id": MEMBER_ID,
            "membership_id": PRIVATE_MEMBERSHIP_ID,
        },
    )

    # Validate the response status code
    assert response.status_code == 200

    # Validate the response body
    response_data = response.json()
    assert response_data["success"] is True
    assert response_data["status_code"] == 200
    assert response_data["message"] == f"Member deleted successfully: {MEMBER_ID}"
    assert response_data["user"]["_id"] == CLUB_ID
    assert response_data["user"]["user_type"] == "CLUB"


def test_remove_member_from_membership_invalid_membership_id(token):
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }

    # Send DELETE request to remove member from membership
    response = client.delete(
        DELETE_MEMBER_ENDPOINT,
        headers=headers,
        params={
            "club_id": CLUB_ID,
            "member_id": MEMBER_ID,
            "membership_id": INVALID_MEMBERSHIP_ID,
        },
    )
    # Validate the response body
    response_data = response.json()
    assert response.status_code == 400
    assert response.headers["Content-Type"] == "application/json"

    # Check response body for expected error message
    response_data = response.json()
    assert response_data["detail"]["message"] == "Membership not found."
