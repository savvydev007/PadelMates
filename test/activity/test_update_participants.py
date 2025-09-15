from test import client

import pytest

FULLY_PAID = True
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
ACTIVITY_JOIN_ID = "66582d82e038e9eb9bd7601f"
DESCRIPTION = "This is a demo description."
URL = "/home/activity/update_participant"
ARRIVED = True


@pytest.fixture
def token():
    user = "hamzaclub@gmail.com"
    password = "123123"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


def test_update_participant(token):
    url = URL
    activity_join_id = ACTIVITY_JOIN_ID
    club_id = CLUB_ID
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "arrived": ARRIVED,
        "description": DESCRIPTION,
        "fully_paid": FULLY_PAID,
        "payment_info": [],
    }
    response = client.patch(
        url,
        params={"activity_join_id": activity_join_id, "club_id": club_id},
        headers=headers,
        json=payload,
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Updated participant successfully."
    assert response.json()["detail"]["_id"] == CLUB_ID
    assert response.json()["detail"]["user_type"] == "CLUB"
