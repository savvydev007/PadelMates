from test import client
from typing import Generator, List, Optional, Tuple

import pytest
from bson import ObjectId

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


@pytest.fixture
def token():
    user = "hamzaclub@gmail.com"
    password = "123123"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


@pytest.fixture
def existing_match_activity_record() -> Generator[
    Tuple[ObjectId, List[str]], None, None
]:
    db = mongodb_client[DBInfo.database][CollInfo.activity_records]
    activity_record_id = ObjectId("64ecc0c0031f97bdc479c5f2")

    # Fetch the existing document
    existing_record = db.find_one({"_id": activity_record_id})

    original_players: List[str] = (
        existing_record.get("players", []) if existing_record else []
    )

    # Temporarily remove players
    db.update_one({"_id": activity_record_id}, {"$set": {"players": []}})

    yield activity_record_id, original_players

    # Restore the original players after the test
    db.update_one({"_id": activity_record_id}, {"$set": {"players": original_players}})


@pytest.fixture
def existing_tournament_activity_record() -> Generator[
    Tuple[ObjectId, List[str]], None, None
]:
    db = mongodb_client[DBInfo.database][CollInfo.activity_records]
    activity_record_id = ObjectId("64ee2da0031f97bdc4bd887b")

    # Fetch the existing document
    existing_record = db.find_one({"_id": activity_record_id})

    original_players: List[str] = (
        existing_record.get("players", []) if existing_record else []
    )

    # Temporarily remove players
    db.update_one({"_id": activity_record_id}, {"$set": {"players": []}})

    yield activity_record_id, original_players

    # Restore the original players after the test
    db.update_one({"_id": activity_record_id}, {"$set": {"players": original_players}})


@pytest.fixture
def existing_training_activity_record() -> Generator[
    Tuple[ObjectId, List[str]], None, None
]:
    db = mongodb_client[DBInfo.database][CollInfo.activity_records]
    activity_record_id = ObjectId("64ece782031f97bdc4813bd9")

    # Fetch the existing document
    existing_record = db.find_one({"_id": activity_record_id})

    original_players: List[str] = (
        existing_record.get("players", []) if existing_record else []
    )

    # Temporarily remove players
    db.update_one({"_id": activity_record_id}, {"$set": {"players": []}})

    yield activity_record_id, original_players

    # Restore the original players after the test
    db.update_one({"_id": activity_record_id}, {"$set": {"players": original_players}})


@pytest.mark.skip(reason="Will activate after the feature is added.")
def test_lock_slot_match(token, existing_match_activity_record):
    activity_record_id, _ = existing_match_activity_record
    player_names = [
        ["test_player1"],
        ["test_player2"],
        ["test_player3"],
        ["test_player4"],
    ]

    response = client.patch(
        f"/home/activity/lock_slot?activity_records_id={activity_record_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={
            "accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=player_names,
    )

    assert response.status_code == 200  # Expecting 200 instead of 201
    data = response.json()
    assert data["status_code"] == 201  # Verifying the status_code in the response body
    assert data["success"] is True
    assert data["message"] == "Locked slot for players successfully."
    assert data["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert data["user"]["players"] == [
        "__lock_slot__001__test_player1",
        "__lock_slot__002__test_player2",
        "__lock_slot__003__test_player3",
        "__lock_slot__004__test_player4",
    ]


@pytest.mark.skip(reason="Will activate after the feature is added.")
@pytest.mark.skip(reason="Its not completeted so")
def test_lock_slot_match_max_players_exceeded(token, existing_match_activity_record):
    activity_record_id, _ = existing_match_activity_record
    player_names = [
        ["test_player1"],
        ["test_player2"],
        ["test_player3"],
        ["test_player4"],
        ["test_player5"],  # Adding an extra player to exceed the maximum
    ]
    response = client.patch(
        f"/home/activity/lock_slot?activity_records_id={activity_record_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={
            "accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=player_names,
    )
    assert response.status_code == 400


def test_lock_slot_tournament_within_max_players(
    token, existing_tournament_activity_record
):
    activity_record_id, _ = existing_tournament_activity_record
    player_names = [["test_player1"], ["test_player2"]]
    response = client.patch(
        f"/home/activity/lock_slot?activity_records_id={activity_record_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={
            "accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=player_names,
    )
    assert (
        response.status_code == 200
    )  # Expecting a 200 status code for successful locking


def test_lock_slot_tournament_exceed_max_players(
    token, existing_tournament_activity_record
):
    activity_record_id, _ = existing_tournament_activity_record
    player_names = [["test_player1", "test_player2", "test_player3"]]
    response = client.patch(
        f"/home/activity/lock_slot?activity_records_id={activity_record_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={
            "accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=player_names,
    )
    assert response.status_code == 400  # Expecting a 400 status code for bad request
    assert (
        response.json()["detail"]["message"] == "Add 1 name in inner list for Activity."
    )


def test_lock_slot_training_exceed_max_players(
    token, existing_training_activity_record
):
    activity_record_id, _ = existing_training_activity_record
    player_names = [
        ["test_player1"],
        ["test_player2"],
        ["test_player3"],
        ["test_player4"],
        ["test_player5"],  # Adding a fifth player to exceed the maximum allowed
    ]
    response = client.patch(
        f"/home/activity/lock_slot?activity_records_id={activity_record_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={
            "accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=player_names,
    )
    assert response.status_code == 400  # Expecting a 400 status code for bad request
    assert (
        response.json()["detail"]["message"]
        == "Added players(5) + current players(0) is greater than total no. of players(1)."
    )


def test_lock_slot_training_within_max_player(token, existing_training_activity_record):
    activity_record_id, _ = existing_training_activity_record
    player_names = [["test_player1"]]
    response = client.patch(
        f"/home/activity/lock_slot?activity_records_id={activity_record_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={
            "accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=player_names,
    )
    assert (
        response.status_code == 200
    )  # Expecting a 200 status code for successful locking
    assert response.json()["message"] == "Locked slot for players successfully."


def test_lock_slot_training_within_max_players(
    token, existing_training_activity_record
):
    activity_record_id, _ = existing_training_activity_record
    player_names = [["test_player1"], ["test_player2"]]
    response = client.patch(
        f"/home/activity/lock_slot?activity_records_id={activity_record_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={
            "accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=player_names,
    )
    assert response.status_code == 400  # Expecting a 400 status code for bad request
    assert (
        response.json()["detail"]["message"]
        == "Added players(2) + current players(0) is greater than total no. of players(1)."
    )


def test_lock_slot_training_with_one_player(token, existing_training_activity_record):
    activity_record_id, _ = existing_training_activity_record
    player_names = [["test_player1"]]
    response = client.patch(
        f"/home/activity/lock_slot?activity_records_id={activity_record_id}&club_id=rjLeihzwivTpZSYQ6QvbQdWYxG13",
        headers={
            "accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=player_names,
    )
    assert (
        response.status_code == 200
    )  # Expecting a 200 status code for successful locking
    assert response.json()["message"] == "Locked slot for players successfully."
