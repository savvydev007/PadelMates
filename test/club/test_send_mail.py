from test import client

import pytest

# Example payload for sending email to specific followers
SEND_MAIL_PAYLOAD = {
    "follower_ids": [
        "eIgWfTPQ5TdkysPrrwutYfzz6Vf2",
        "V3W9gYJdRSUlSUN7FwPScFF0VYo2",
        "wx1tiYMcLvXBnVCWq89rXyGvYK43",
        "vK99l14t2Ih3ywoBMlJBj2Fdluk2",
        "mXkGo1RMWAXSVKr34bFXy5yonj62",
    ],
    "subject": "Subject of email",
    "body": "Body of the email",
    "email_all_followers": False,
}


def generate_token():
    user = "hamzaclub@gmail.com"
    password = "123123"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


@pytest.mark.parametrize("SEND_MAIL_PAYLOAD", [SEND_MAIL_PAYLOAD])
def test_send_email_to_specific_followers(SEND_MAIL_PAYLOAD):
    token = generate_token()
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }

    response = client.post(
        "/club/follower/send_mail", json=SEND_MAIL_PAYLOAD, headers=headers
    )
    assert response.status_code == 200
    response_data = response.json()
    assert response_data["success"] is True
    assert response_data["message"] == "Email Sent Successfully"
    assert "_id" in response_data["user"]
    assert response_data["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response_data["user"]["user_type"] == "CLUB"
