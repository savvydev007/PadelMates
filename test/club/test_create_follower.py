from test import client

CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
PLAYER = "jOX47Vsd9sdf9z087NhqZ2sdf685"

CREATE_FOLLOWER_PAYLOAD = {
    "club_id": CLUB_ID,
    "player_id": PLAYER,
}


def test_create_follower():
    headers = {
        "accept": "application/json",
    }

    url = f"/club/follower/?club_id={CLUB_ID}&player_id={PLAYER}"
    response = client.post(url, headers=headers)
    assert response.status_code in [200, 201]
    response_data = response.json()
    assert response_data["success"] is True
    assert response_data["message"].startswith("Follower created successfully")
    assert "_id" in response_data["user"]
