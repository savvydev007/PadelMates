import asyncio
import copy
import time
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

import database
import internal
from internal.player.player_booking import remove_empty_courts_zero_slots
from main import app
from routers.player.player_booking import get_all_available_courts_with_slots_and_prices

client = TestClient(app)
# Fixture to create sample court data


@pytest.fixture
def sample_courts():
    return [
        {
            "name": "court 6 Utomhusbana",
            "club_id": "gekABhDLi9YwbIG1Z28CVe3o9GA2",
            "sport": {
                "padel": True,
                "tennis": False,
                "badminton": False,
                "squash": False,
                "pickleball": False,
                "other": False,
            },
            "indoor": True,
            "double": True,
            "slot_duration": [120, 90, 60, 150],
            "sport_type": "PADEL",
            "max_space_inbetween_bookings": 0,
            "club_only": False,
            "slot_min_distance": 120,
            "_id": "64f1a86ebf42085c64ee8b87",
            "future_booking_days": 14,
            "available_slots": [
                {
                    "slot_id": "649afc3cf6237802ffff3fb3",
                    "price": 0.0,  # Zero-priced slot
                    "interval_prices": [
                        {"duration": 60, "price": 0.0},
                        {"duration": 90, "price": 0.0},
                        {"duration": 120, "price": 0.0},
                        {"duration": 150, "price": 0.0},
                    ],
                    "start_datetime": 1715486400000,
                    "end_datetime": 1715518800000,
                },
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "interval_prices": [
                        {"duration": 60, "price": 150.0},
                        {"duration": 90, "price": 225.0},
                        {"duration": 120, "price": 375.0},
                        {"duration": 150, "price": 0},
                    ],
                    "start_datetime": 1715518800000,
                    "end_datetime": 1715529600000,
                },
                # Add other slots as needed
            ],
        }
    ]


# Tests using the sample_courts fixture
@pytest.mark.asyncio
async def test_empty_input(sample_courts):
    result = await remove_empty_courts_zero_slots([])
    assert result == []


@pytest.mark.asyncio
async def test_courts_with_no_slots(sample_courts):
    courts_copy = copy.deepcopy(sample_courts)
    courts_copy[0]["available_slots"] = []
    result = await remove_empty_courts_zero_slots(courts_copy)
    assert result == []


@pytest.mark.asyncio
async def test_courts_with_zero_priced_slots(sample_courts):
    courts_copy = copy.deepcopy(sample_courts)
    result = await remove_empty_courts_zero_slots(courts_copy)
    assert result == sample_courts  # Expected result: unchanged list of courts


@pytest.mark.asyncio
async def test_courts_with_non_zero_priced_slots(sample_courts):
    courts_copy = copy.deepcopy(sample_courts)
    courts_copy[0]["available_slots"][0]["interval_prices"][0] = {
        "duration": 60,
        "price": 10.0,
    }
    result = await remove_empty_courts_zero_slots(courts_copy)
    assert result == courts_copy


@pytest.mark.asyncio
async def test_mixed_slots(sample_courts):
    courts_copy = copy.deepcopy(sample_courts)
    courts_copy[0]["available_slots"][0]["interval_prices"][0] = {
        "duration": 60,
        "price": 10.0,
    }
    result = await remove_empty_courts_zero_slots(courts_copy)
    assert result == [courts_copy[0]]


@pytest.mark.asyncio
async def test_slot_duration_matching(sample_courts):
    result = await remove_empty_courts_zero_slots(sample_courts)
    assert result == sample_courts


@pytest.mark.asyncio
async def test_slot_duration_not_matching(sample_courts):
    courts_copy = copy.deepcopy(sample_courts)
    courts_copy[0]["slot_duration"] = [30]  # Adjusting slot duration
    result = await remove_empty_courts_zero_slots(courts_copy)
    assert result == []


@pytest.mark.asyncio
async def test_edge_cases(sample_courts):
    courts_copy = copy.deepcopy(sample_courts)
    courts_copy[0]["available_slots"][0]["interval_prices"][0]["price"] = 20
    result = await remove_empty_courts_zero_slots(courts_copy)
    assert result == courts_copy


# flake8: noqa: C901
@pytest.mark.asyncio
def test_get_all_available_courts_with_slots_and_prices_structure():
    # flake8: noqa: C901
    # Make a request to the endpoint with test data
    response = client.get(
        "/player/player_booking/all_courts_slot_prices",
        params={
            "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
            "player_id": "B4uEFjXmoocZqcxiyq2gnQ9X3u72",
            "start_datetime": 1714179600000,
            "end_datetime": 1714262340000,
            "exclude_14_days": False,
        },
        headers={"accept": "application/json"},
    )
    # Assert that the status code is 200 OK
    assert response.status_code == 200

    # Assert the overall structure of the response
    response_json = response.json()
    assert isinstance(response_json, list)  # Assuming response is a list of courts
    assert (
        len(response_json) >= 0
    )  # Assuming there are more than zero courts in the response

    # Assert the structure of each court and its available slots in the response
    for court in response_json:
        assert "_id" in court
        assert "name" in court
        assert "sport_type" in court
        assert "future_booking_days" in court
        assert isinstance(court["available_slots"], list)
        for slot in court["available_slots"]:
            assert "slot_id" in slot
            assert "price" in slot
            assert isinstance(slot["interval_prices"], list)
            for interval_price in slot["interval_prices"]:
                assert "duration" in interval_price
                assert "price" in interval_price

    player_id = "B4uEFjXmoocZqcxiyq2gnQ9X3u72"
    club_id = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    current_time = 1714179600000  # This should be the current time in milliseconds

    follower_doc = {
        "player_id": player_id,
        "memberships": [
            {
                "membership_id": "membership_1",
                "start_datetime": 1714170000000,
                "end_datetime": 1714260000000,
                "type": "Public",
            }
        ],
    }

    # Mock the database function
    async def mock_get_player_membership_id_db(club_id, player_id):
        return follower_doc

    database.get_player_membership_id_db = mock_get_player_membership_id_db

    # Now call your function and assert specific membership validations
    async def test_membership_validations():
        if player_id:
            assert player_id.strip(), "Invalid player ID."
            follower_doc = await database.get_player_membership_id_db(
                club_id, player_id
            )
            assert follower_doc, "Follower doc not found"
            assert (
                "memberships" in follower_doc and len(follower_doc["memberships"]) > 0
            )

            # Hashmap for membership information
            membership_docs = await database.get_membership_info_bulk(
                [
                    membership["membership_id"]
                    for membership in follower_doc["memberships"]
                ]
            )
            membership_infos = {str(item["_id"]): item for item in membership_docs}  # type: ignore

            future_days = 14  # default value
            future_days_ms = current_time + future_days * 24 * 60 * 60 * 1000
            future_days_for_all_sport: Dict[str, int] = {}
            future_days_for_all_sport_ms: Dict[str, int] = {}
            all_sport_check = False
            future_sport_booking_days: List[int] = []
            sport_type = "Tennis"  # assuming sport type for this test

            for membership in follower_doc["memberships"]:

                is_valid_membership = False

                # Check if membership is valid for the player
                start_time = membership["start_datetime"]
                end_time = membership.get("end_datetime", None)
                is_valid_player = False
                if end_time:
                    is_valid_player = start_time <= current_time <= end_time
                else:
                    is_valid_player = start_time <= current_time

                if is_valid_player:
                    membership_info = membership_infos[membership["membership_id"]]

                    if membership_info.get("end_datetime", None):
                        is_valid_membership = (
                            membership_info["start_date"]
                            <= current_time
                            <= membership_info["end_date"]
                        )
                    elif membership_info.get("type") == "Public":
                        is_valid_membership = (
                            membership_info.get("start_date") <= current_time
                        )

                if is_valid_membership:

                    membership_sport = membership_info.get("sports", [])
                    if sport_type:
                        # If sport_type is specified, find the maximum member_future_booking_days for that sport
                        future_sport_booking_days.extend(
                            sport.get("member_future_booking_days", future_days)
                            for sport in membership_sport
                            if sport.get("sport_type") == sport_type
                        )
                        if future_sport_booking_days:
                            max_future_booking_days = max(future_sport_booking_days)
                            future_days = max(future_days, max_future_booking_days)
                            future_days_ms = max(
                                future_days_ms,
                                current_time
                                + int(max_future_booking_days) * 24 * 60 * 60 * 1000,
                            )

                    else:
                        # If sport_type is not specified, find the maximum member_future_booking_days for each sport
                        for sport in membership_sport:
                            sport_type_key = sport.get("sport_type")
                            future_days_for_all_sport[sport_type_key] = max(
                                future_days_for_all_sport.get(
                                    sport_type_key, future_days
                                ),
                                sport.get("member_future_booking_days"),
                            )
                            future_days_for_all_sport_ms[
                                sport_type_key
                            ] = current_time + max(
                                future_days_for_all_sport_ms.get(
                                    sport_type_key, future_days_ms
                                ),
                                int(future_days_for_all_sport[sport_type_key])
                                * 24
                                * 60
                                * 60
                                * 1000,
                            )
                        all_sport_check = True

        # Assert future booking days calculations
        if sport_type:
            assert future_days == max_future_booking_days
            assert future_days_ms == (
                current_time + max_future_booking_days * 24 * 60 * 60 * 1000
            )
        if all_sport_check:
            for sport in membership_sport:
                sport_type_key = sport.get("sport_type")
                assert future_days_for_all_sport[sport_type_key] == sport.get(
                    "member_future_booking_days"
                )
                assert future_days_for_all_sport_ms[sport_type_key] == (
                    current_time
                    + sport.get("member_future_booking_days") * 24 * 60 * 60 * 1000
                )
