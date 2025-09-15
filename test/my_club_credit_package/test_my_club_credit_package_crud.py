"""
Create Update Delete Credit Package
"""
import os
import sys

import pytest
from fastapi.testclient import TestClient

from main import app

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize test client
client = TestClient(app)

# Constants
CREDIT_PACKAGE_ID = ""
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
INFORMATION = "Best For Winter Session"
TITLE = "Hardeep Test 2535"
PERIOD = 1
PRICE = 50
CREDIT = 200
NEW_TITLE = "Hardeep 2535"
NEW_PRICE = 100
NEW_CREDIT = 250
NEW_PERIOD = 2
POST_PAYLOAD = {
    "title": TITLE,
    "period": PERIOD,
    "information": INFORMATION,
    "usp": ["USP 1", "USP 2"],
    "price": PRICE,
    "credit": CREDIT,
}
UPDATE_PAYLOAD = {
    "title": NEW_TITLE,
    "period": NEW_PERIOD,
    "information": INFORMATION,
    "usp": ["USP 1", "USP 2"],
    "price": NEW_PRICE,
    "credit": NEW_PERIOD,
}


def generate_token():
    user = "hamzaclub@gmail.com"
    password = 123123
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    token = response.json()["user"]["jwt"]
    return token


# Test Cases
@pytest.mark.parametrize("url", ["/club/creditpackage/crud"])
def test_my_club_credit_package(url):
    token = generate_token()
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }

    # Create a new credit package for a club.
    create_response = client.post(
        url=f"/club/creditpackage/crud?club_id={CLUB_ID}",
        headers=headers,
        json=POST_PAYLOAD,
    )
    assert create_response.status_code == 201
    assert create_response.headers["Content-Type"] == "application/json"
    CREDIT_PACKAGE_ID = create_response.json()["detail"]["credit_package_id"]
    expected_create_response_data_json = {
        "status_code": 201,
        "success": True,
        "message": "Credit Package Created Successfully",
        "detail": {
            "credit_package_id": CREDIT_PACKAGE_ID,
        },
    }

    # Create a new credit package for a club.
    assert create_response.json() == expected_create_response_data_json
    get_response = client.get(
        url=f"{url}?credit_package_id={CREDIT_PACKAGE_ID}", headers=headers
    )
    assert get_response.status_code == 200
    assert get_response.headers["Content-Type"] == "application/json"
    expected_get_response = {
        "credit_package_id": CREDIT_PACKAGE_ID,
        "club_id": CLUB_ID,
        "title": TITLE,
        "period": PERIOD,
        "information": INFORMATION,
        "usp": ["USP 1", "USP 2"],
        "price": PRICE,
        "credit": CREDIT,
    }
    assert get_response.json() == expected_get_response

    # Update an existing credit package for a club.
    update_response = client.patch(
        url=f"{url}?credit_package_id={CREDIT_PACKAGE_ID}&club_id={CLUB_ID}",
        headers=headers,
        json=UPDATE_PAYLOAD,
    )
    assert update_response.status_code == 200
    assert update_response.headers["Content-Type"] == "application/json"
    expected_update_response = {
        "status_code": 200,
        "success": True,
        "message": "Credit Package Updated Successfully",
        "detail": {
            "credit_package_id": CREDIT_PACKAGE_ID,
        },
    }
    assert update_response.json() == expected_update_response

    # Delete a credit package associated with a club.
    delete_response = client.delete(
        url=f"{url}?credit_package_id={CREDIT_PACKAGE_ID}&club_id={CLUB_ID}",
        headers=headers,
    )
    delete_response.status_code == 200
    expected_delete_response = {
        "status_code": 200,
        "success": True,
        "message": "Credit Package Deleted Successfully",
        "detail": {"credit_package_id": CREDIT_PACKAGE_ID},
    }
    assert delete_response.json() == expected_delete_response

    # Retrieve information about all credit packages available in a club.
    get_all_credit_response = client.get(
        url=f"club/creditpackage/?club_id={CLUB_ID}", headers=headers
    )
    assert get_all_credit_response.status_code == 200
    assert get_all_credit_response.headers["Content-Type"] == "application/json"
