"""
Create Update Delete Club Credit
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
ENDPOINT = "/club/credit/"
CRUD_ENDPOINT = "/club/credit/crud"
PLAYER_ID = "ZRNFlPILi1XOMOISPQmnotoh4gr1"
SHOW_EXPIRED = True
SHOW_REMOVED = False
LIMIT = 3
SKIP = 0
START_DATE = 1714650571511
EXPIRE_DATE = 2976955212262
CREDITS = 50.1
NOTES = "this is a note"
CREDITS_ID = ""
CREDIT_PACKAGE_ID = "655c552e5e47e451b962dbf0"
global_credit_id = None

POST_PAYLOAD = {
    "player_id": PLAYER_ID,
    "expire_at": EXPIRE_DATE,
    "credits": CREDITS,
    "note": NOTES,
}
PATCH_PAYLOAD = {"expire_at": EXPIRE_DATE, "set_credits": 100, "note": NOTES}


def generate_token():
    user = "hamzaclub@gmail.com"
    password = 123123
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


@pytest.mark.parametrize("url", [f"{CRUD_ENDPOINT}"])
def test_membership_crud_operations(url):
    token = generate_token()
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    # get_all_credits_info_of_club
    # Retrieve information about all credits available.
    get_all_credits_info_of_club_url = f"{ENDPOINT}?club_id={CLUB_ID}&palyer_id={PLAYER_ID}&?show_expired={SHOW_EXPIRED}&show_expired={SHOW_REMOVED}&limt={LIMIT}"
    get_all_credits_response = client.get(
        get_all_credits_info_of_club_url, headers=headers
    )
    assert get_all_credits_response.headers["Content-Type"] == "application/json"
    assert get_all_credits_response.status_code == 200

    # Get Credit Docs Of Credit Package
    # Retrieve credit documents based on the credit package ID and specified filters.
    get_credit_docs_of_credit_package_url = f"{ENDPOINT}?club_id={CLUB_ID}&credit_package_id={CREDIT_PACKAGE_ID}&show_expired={SHOW_EXPIRED}&show_expired={SHOW_REMOVED}&limit={LIMIT}"
    get_credit_docs_of_credit_package_response = client.get(
        get_credit_docs_of_credit_package_url, headers=headers
    )
    assert (
        get_credit_docs_of_credit_package_response.headers["Content-Type"]
        == "application/json"
    )
    assert get_credit_docs_of_credit_package_response.status_code == 200
    # Create credits
    # Create a new club credits info by adding the credits to the player.
    url_create = "/club/credit/crud?club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13"
    create_response = client.post(url_create, json=POST_PAYLOAD, headers=headers)
    assert create_response.status_code == 201
    assert create_response.headers["Content-Type"] == "application/json"
    assert create_response.json()["success"] is True
    assert create_response.json()["message"] == "Credits added Successfully"
    global_credit_id = create_response.json()["detail"]["credits_id"]

    # Get credits
    # Retrieve information about a specific credit.
    get_url = f"{CRUD_ENDPOINT}?credits_id={global_credit_id}"
    get_credit_response = client.get(get_url, headers=headers)
    assert get_credit_response.headers["Content-Type"] == "application/json"
    assert get_credit_response.status_code == 200
    assert get_credit_response.json()["credits_id"] == global_credit_id
    assert get_credit_response.json()["club_id"] == CLUB_ID

    # Update credits
    # Update an existing credits info for a club.
    update_url = f"{CRUD_ENDPOINT}?credits_id={global_credit_id}&club_id={CLUB_ID}"
    update_response = client.patch(update_url, json=PATCH_PAYLOAD, headers=headers)
    assert update_response.status_code == 200
    assert update_response.json()["success"] is True
    assert update_response.json()["message"] == "Credits info updated successfully"
    assert update_response.json()["detail"]["credits_id"] == global_credit_id

    # Delete credits
    # Delete a credits document associated with a club.
    delete_url = f"{CRUD_ENDPOINT}?credits_id={global_credit_id}&club_id={CLUB_ID}"
    delete_response = client.delete(delete_url, headers=headers)
    assert delete_response.headers["Content-Type"] == "application/json"
    assert delete_response.json()["status_code"] == 200
    assert delete_response.json()["success"] is True
    assert delete_response.json()["message"] == "Credits deleted successfully"
    assert delete_response.json()["detail"]["credits_id"] == global_credit_id
