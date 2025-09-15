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
COACH_ID = ""
API_ENDPOINT_CRUD = "/club/coach/crud"
CLUB_COACH_ENDPOINT = "/club/coach/"
COACH_NAME = "NewMan5"
COACH_POST_PAYLOAD = {
    "name": COACH_NAME,
    "club_id": CLUB_ID,
    "info": "Padding Coach, 10 years of experience",
    "photo_url": "",
}

COACH_UPDATE_PAYLOAD = {
    "name": "John Doe22",
    "info": "Padding Coach, 10 years of experience",
    "photo_url": "https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png",
}


def generate_token():
    user = "hamzaclub@gmail.com"
    password = 123123
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


@pytest.mark.parametrize("url", [f"{API_ENDPOINT_CRUD}"])
def test_membership_crud_operations(url):
    token = generate_token()
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    # get_all_coach_for_club
    get_all_coach_url = f"{CLUB_COACH_ENDPOINT}?club_id={CLUB_ID}"
    get_all_response = client.get(get_all_coach_url, headers=headers)
    assert get_all_response.headers["Content-Type"] == "application/json"
    assert get_all_response.status_code == 200

    # Create Coach
    create_response = client.post(url, json=COACH_POST_PAYLOAD, headers=headers)
    assert create_response.status_code == 201
    assert create_response.headers["Content-Type"] == "application/json"
    create_response_data = create_response.json()
    CREATED_COACH_ID = create_response_data["user"]["coach_id"]

    # Get Coach
    get_url = f"{API_ENDPOINT_CRUD}?coach_id={CREATED_COACH_ID}"
    get_coach_response = client.get(get_url, headers=headers)
    assert get_coach_response.headers["Content-Type"] == "application/json"
    assert get_coach_response.json()["club_id"] == CLUB_ID
    assert get_coach_response.json()["name"] == COACH_NAME
    assert get_coach_response.status_code == 200

    # Update Coach
    update_url = f"{API_ENDPOINT_CRUD}?coach_id={CREATED_COACH_ID}"
    update_response = client.patch(
        update_url, json=COACH_UPDATE_PAYLOAD, headers=headers
    )
    assert update_response.status_code == 200
    assert update_response.json()["success"] is True

    # # Delete Caach
    delete_url = f"/club/coach/crud?coach_id={CREATED_COACH_ID}"
    delete_response = client.delete(delete_url, headers=headers)
    assert delete_response.headers["Content-Type"] == "application/json"
    assert delete_response.json()["status_code"] == 200
    assert delete_response.json()["success"] is True
    assert (
        f"Coach deleted successfully for coach_id: {CREATED_COACH_ID}"
        in delete_response.json()["message"]
    )
