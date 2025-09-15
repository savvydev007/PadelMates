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
GUEST_USER_ID = "65a6367a9c3d9cb6186f23d6"

NEW_NAME = "John Doe"
NEW_EMAIL = "john.doe@example.com"
PHONE_NUMBER = "+25552652622"
DATE_OF_BIRTH = 8955542264

LIMIT = 20
SKIP = 0

UPDATE_PAYLOAD = {
    "name": NEW_NAME,
    "email": NEW_EMAIL,
    "club_id": CLUB_ID,
    "phone_number": PHONE_NUMBER,
    "date_of_birth": DATE_OF_BIRTH,
}

CREATE_PAYLOAD = {
    "name": NEW_NAME,
    "email": NEW_EMAIL,
    "club_id": CLUB_ID,
    "phone_number": PHONE_NUMBER,
    "date_of_birth": DATE_OF_BIRTH,
}


@pytest.fixture
def token():
    # Implement logic to obtain the JWT token
    response = client.post("/login", json={"email": USER, "password": PASSWORD})
    response.raise_for_status()  # Raise an error if the request fails
    data = response.json()
    return data.get("user").get("jwt")


def create_guest_user(token):
    # Create Guest User
    create_response = client.post(
        "/guest/crud",
        headers={"Authorization": f"Bearer {token}"},
        json=CREATE_PAYLOAD,
    )

    guest_user_detail = create_response.json().get("detail")
    guest_user_id = guest_user_detail.get("guest_user_id")

    return guest_user_id


def test_get_guest_users(token):
    # Make the GET request
    response = client.get(
        f"/guest/crud?club_id={CLUB_ID}&limit={LIMIT}&skip={SKIP}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Check that the response status code is 200 (OK)
    assert response.status_code == 200

    # Parse the response JSON
    data = response.json()

    assert isinstance(data, list)  # Check if response is a list

    # Check the structure and values of the response
    expected_keys = [
        "_id",
        "name",
        "club_id",
        "phone_number",
        "date_of_birth",
        "email",
        "activity_record_ids",
    ]

    # Check that each expected key is present in the response
    for item in data:
        assert all(key in item for key in expected_keys)


def test_update_guest_user_info(token):
    guest_user_id = create_guest_user(token)

    # Update Guest User
    update_response = client.patch(
        f"/guest/crud?guest_user_id={guest_user_id}",
        headers={"Authorization": f"Bearer {token}"},
        json=UPDATE_PAYLOAD,
    )

    assert update_response.status_code == 200
    assert update_response.headers["Content-Type"] == "application/json"

    expected_update_response = {
        "status_code": 200,
        "success": True,
        "message": "Guest User Updated successfully.",
        "detail": {
            "guest_user_id": guest_user_id,
        },
    }

    assert update_response.json() == expected_update_response


def test_remove_guest_user_info(token):
    guest_user_id = create_guest_user(token)

    delete_response = client.delete(
        f"/guest/crud?guest_user_id={guest_user_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert delete_response.status_code == 200
    assert delete_response.headers["Content-Type"] == "application/json"

    expected_response = {
        "status_code": 200,
        "success": True,
        "message": "Guest user deleted successfully.",
        "user": {
            "guest_user_id": guest_user_id,
        },
    }

    assert delete_response.json() == expected_response


def test_get_guest_user(token):
    guest_user_id = create_guest_user(token)

    # Make the GET request
    response = client.get(
        f"/guest/crud?club_id={CLUB_ID}&guest_user_id={guest_user_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Check that the response status code is 200 (OK)
    assert response.status_code == 200

    # Parse the response JSON
    data = response.json()

    # Check the structure and values of the response
    expected_keys = [
        "_id",
        "name",
        "club_id",
        "phone_number",
        "date_of_birth",
        "email",
        "activity_record_ids",
    ]

    # Check that each expected key is present in the response
    for item in data:
        assert all(key in item for key in expected_keys)


def test_create_guest_user(token):
    create_response = client.post(
        "/guest/crud",
        headers={"Authorization": f"Bearer {token}"},
        json=CREATE_PAYLOAD,
    )

    assert create_response.status_code == 201
    assert create_response.headers["Content-Type"] == "application/json"

    guest_user_detail = create_response.json().get("detail")
    expected_update_response = {
        "status_code": 201,
        "success": True,
        "message": "Guest User Created successfully.",
        "detail": {
            "_id": guest_user_detail.get("_id"),
            "guest_user_id": guest_user_detail.get("guest_user_id"),
            "user_type": guest_user_detail.get("user_type"),
        },
    }

    assert create_response.json() == expected_update_response
