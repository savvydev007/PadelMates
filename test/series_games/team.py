import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from main import app
from routers.series_games.league import get_league_registered_unregistered_teams_info

client = TestClient(app)


@pytest.fixture
def token():
    """
    Authenticates the user with a specific email and password, retrieves the JWT token from the response.

    Returns:
        str: JWT token for user authentication.
    """
    user = "support@padelmates.se"
    password = "support123"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


def test_delete_team(token):
    """
    Test case to verify the functionality of deleting a team using the provided authentication token.

    Args:
        token (str): JWT token used for user authentication.
    """

    team_id = "652fa089fe87573cd8cc3286"

    # Delete the team using the authentication token
    response = client.delete(
        f"/home/seriesgames/team/{team_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Check the response status code and assert the team was deleted and removed set to True in the database
    assert response.status_code == 200
    assert (
        response.json().get("message")
        == f"Team deleted successfully for team_id: {team_id}"
    )

    # Verify the team is removed in the database
    deleted_team = mongodb_client[DBInfo.database][CollInfo.team].find_one(
        {
            "_id": ObjectId(team_id),
        }
    )

    if deleted_team is not None:
        assert deleted_team.get("removed") is True
    else:
        assert False, f"Team with team_id {team_id} not found."

    # Reset the removed flag value to false
    mongodb_client[DBInfo.database][CollInfo.team].find_one_and_update(
        {
            "_id": ObjectId(team_id),
        },
        {"$set": {"removed": False}},
    )


def test_get_league_registered_unregistered_teams_info(token):

    league_id = "6574626cc36fe6039ae0a851"

    response = client.get(
        f"/home/seriesgames/league/{league_id}/new_teams",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200, f"Request failed: {response.text}"
    data = response.json()
    assert "new" in data, "new_registered key not found in response"
    assert "old" in data, "old_registered key not found in response"

    assert isinstance(data["new"], list), "new_registered is not a list"
    assert isinstance(data["old"], list), "old_registered is not a list"
