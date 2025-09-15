import os
import sys
import time

import pytest
from fastapi.testclient import TestClient

from main import app

# Append the path to the parent directory where the main module resides
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize test client
client = TestClient(app)

# Constants
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
DISCOUNT_CRUD_ENDPOINT = "/club/discount_code/crud"
START_DATETIME = 1612819028000
END_DATETIME = 1814028628000
CODE = "ZQQC43"  # Change the Code before running the test
DISCOUNT_POST_DATA = {
    "name": "New year Discount",
    "code": CODE,
    "club_id": CLUB_ID,
    "start_date": START_DATETIME,
    "end_date": END_DATETIME,
    "status": "Active",
    "amount_in_percentage": 10,
    "used": 0,
    "valid_for": {
        "booking": {"status": True},
        "matches": {"status": True},
        "tournaments": {"status": True},
        "training": {"status": True},
    },
}
DISCOUNT_UPDATE_DATA = {
    "name": "New year gold Discount",
    "code": CODE,
    "club_id": CLUB_ID,
    "start_date": START_DATETIME,
    "end_date": END_DATETIME,
    "status": "Active",
    "amount_in_percentage": 10,
    "used": 0,
    "valid_for": {
        "booking": {"status": True},
        "matches": {"status": True},
        "tournaments": {"status": True},
        "training": {"status": True},
    },
}


def generate_token():
    user = "hamzaclub@gmail.com"
    password = "123123"  # Ensure the password is a string
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


@pytest.mark.parametrize("url", [f"{DISCOUNT_CRUD_ENDPOINT}?club_id={CLUB_ID}"])
def test_club_discount_crud_operations(url):
    token = generate_token()
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }

    # Create discount
    create_response = client.post(
        DISCOUNT_CRUD_ENDPOINT, json=DISCOUNT_POST_DATA, headers=headers
    )
    assert create_response.status_code == 201
    assert create_response.headers["Content-Type"] == "application/json"
    create_response_data = create_response.json()
    assert create_response_data["success"] is True
    discount_id = None
    discount_id = create_response_data["user"]["discount_id"]

    # Get discount  /club/discount_code/
    get_url = f"/club/discount_code/crud?discount_id={discount_id}"
    get_discount_response = client.get(get_url, headers=headers)
    assert get_discount_response.status_code == 200
    assert get_discount_response.headers["Content-Type"] == "application/json"

    # Update discount
    update_url = f"{DISCOUNT_CRUD_ENDPOINT}?discount_id={discount_id}"
    update_response = client.patch(
        update_url, headers=headers, json=DISCOUNT_UPDATE_DATA
    )
    assert update_response.status_code == 200
    assert update_response.json()["success"] is True
    current_time = int(time.time()) * 1000
    # Check discount code
    check_url = f"club/discount_code/check?club_id={CLUB_ID}&code={CODE}"
    check_response = client.get(check_url, headers=headers)
    if current_time <= START_DATETIME and current_time >= END_DATETIME:
        assert check_response.status_code == 400
        assert check_response.headers["Content-Type"] == "application/json"
    else:
        assert check_response.status_code == 200

    # Delete discount
    delete_url = f"{DISCOUNT_CRUD_ENDPOINT}?discount_id={discount_id}"
    delete_response = client.delete(delete_url, headers=headers)
    assert delete_response.status_code == 200
    assert delete_response.json()["success"] is True

    # Get all Discount
    get_all_discount_response = client.get(
        f"/club/discount_code?club_id={CLUB_ID}", headers=headers
    )
    assert get_all_discount_response.status_code == 200
