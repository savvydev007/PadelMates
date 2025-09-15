import calendar
from datetime import datetime
from typing import List

import pytest
import pytz
from bson import ObjectId
from fastapi.testclient import TestClient

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from internal.club.info import get_club_timezone
from internal.club.membership import hours_to_mins
from main import app
from utils.util import get_mins_from_timestamp, get_overlap_mins

# Initialize test client
client = TestClient(app)

# Get today's date in UTC
utc = pytz.UTC
today = datetime.now(utc)

# Choosing today's 10:00 AM as the start time in UTC
start = datetime(today.year, today.month, today.day, 10, 0, 0, tzinfo=utc)
# Choosing today's 1:00 PM as the end time in UTC
end = datetime(today.year, today.month, today.day, 13, 0, 0, tzinfo=utc)

# First date of the current month in UTC
membership_start = datetime(today.year, today.month, 1, tzinfo=utc)

# Last date of the current month in UTC
last_day_of_month = calendar.monthrange(today.year, today.month)[1]
membership_end = datetime(
    today.year, today.month, last_day_of_month, 23, 59, 59, 999999, tzinfo=utc
)

# Constants
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
ACTIVITY_TYPE = (
    "booking"  # "booking", "matches", "tournaments", "training", "trainings"
)
START_TIMESTAMP = int(start.timestamp() * 1000)
END_TIMESTAMP = int(end.timestamp() * 1000)

# To add the membership with the period for current month
MEMBERSHIP_START_TIMESTAMP = int(membership_start.timestamp() * 1000)
MEMBERSHIP_END_TIMESTAMP = int(membership_end.timestamp() * 1000)
DISCOUNT_PERCENTAGE = 100
PLAYER_IDS = ["cimlYwvQemUT4HDy6y1TtnIHy6Y2"]


@pytest.fixture()
def setup():
    start_time_in_hours_for_slot = "12:00"
    end_time_in_hours_for_slot = "14:00"
    slot = {
        "name": ACTIVITY_TYPE.capitalize(),
        "club_id": CLUB_ID,
        "origin": "Membership",
        "slot": [
            {
                "interval": 1,
                "dayId": 1,
                "weekday": "Mon",
                "status": True,
                "start_time": start_time_in_hours_for_slot,
                "end_time": end_time_in_hours_for_slot,
                "startTime": "2024-07-10T06:30:45.047Z",
                "endTime": "2024-07-10T08:30:45.047Z",
            },
            {
                "interval": 1,
                "dayId": 2,
                "weekday": "Tue",
                "status": True,
                "start_time": start_time_in_hours_for_slot,
                "end_time": end_time_in_hours_for_slot,
                "startTime": "2024-07-10T06:30:45.047Z",
                "endTime": "2024-07-10T08:30:45.047Z",
            },
            {
                "interval": 1,
                "dayId": 3,
                "weekday": "Wed",
                "status": True,
                "start_time": start_time_in_hours_for_slot,
                "end_time": end_time_in_hours_for_slot,
                "startTime": "2024-07-10T06:30:45.047Z",
                "endTime": "2024-07-10T08:30:45.047Z",
            },
            {
                "interval": 1,
                "dayId": 4,
                "weekday": "Thu",
                "status": True,
                "start_time": start_time_in_hours_for_slot,
                "end_time": end_time_in_hours_for_slot,
                "startTime": "2024-07-10T06:30:45.047Z",
                "endTime": "2024-07-10T08:30:45.047Z",
            },
            {
                "interval": 1,
                "dayId": 5,
                "weekday": "Fri",
                "status": True,
                "start_time": start_time_in_hours_for_slot,
                "end_time": end_time_in_hours_for_slot,
                "startTime": "2024-07-10T06:30:45.047Z",
                "endTime": "2024-07-10T08:30:45.047Z",
            },
            {
                "interval": 1,
                "dayId": 6,
                "weekday": "Sat",
                "status": True,
                "start_time": start_time_in_hours_for_slot,
                "end_time": end_time_in_hours_for_slot,
                "startTime": "2024-07-10T06:30:45.047Z",
                "endTime": "2024-07-10T08:30:45.047Z",
            },
            {
                "interval": 1,
                "dayId": 7,
                "weekday": "Sun",
                "status": True,
                "start_time": start_time_in_hours_for_slot,
                "end_time": end_time_in_hours_for_slot,
                "startTime": "2024-07-10T06:30:45.047Z",
                "endTime": "2024-07-10T08:30:45.047Z",
            },
        ],
    }
    inserted_slot = mongodb_client[DBInfo.database][CollInfo.slots].insert_one(slot)

    membership = {
        "name": "Test case membership",
        "type": "Private",
        "club_id": CLUB_ID,
        "created_by": CLUB_ID,
        "managed_by": "6437e4de69fff3f7b2049383",
        "product_id": None,
        "price_id": None,
        "start_date": 1719784800000,
        "end_date": 1722463199999,
        "price": 100,
        "period": "Monthly",
        "usp_1": "20% on matches and trainings",
        "usp_2": "Free tshirt and water bottle",
        "usp_3": "20% on matches and trainings",
        "usp_4": "Free tshirt and water bottle",
        "information": "This is a public membership",
        "discount": 25,
        "discount_validity": {
            "booking": {"status": True, "slot_id": str(inserted_slot.inserted_id)},
            "matches": {"status": True, "slot_id": str(inserted_slot.inserted_id)},
            "tournaments": {"status": True, "slot_id": str(inserted_slot.inserted_id)},
            "training": {"status": True, "slot_id": str(inserted_slot.inserted_id)},
        },
        "sports": [
            {
                "member_future_booking_days": 28,
                "sport_type": "PADEL",
                "activities": [
                    {
                        "activity_type": "BOOKING",
                        "discount_percentage": DISCOUNT_PERCENTAGE,
                        "status": True,
                        "slot_id": str(inserted_slot.inserted_id),
                    },
                    {
                        "activity_type": "MATCH",
                        "discount_percentage": DISCOUNT_PERCENTAGE,
                        "status": False,
                        "slot_id": str(inserted_slot.inserted_id),
                    },
                    {
                        "activity_type": "TOURNAMENT",
                        "discount_percentage": DISCOUNT_PERCENTAGE,
                        "status": True,
                        "slot_id": str(inserted_slot.inserted_id),
                    },
                    {
                        "activity_type": "TRAINING",
                        "discount_percentage": DISCOUNT_PERCENTAGE,
                        "status": True,
                        "slot_id": str(inserted_slot.inserted_id),
                    },
                ],
            },
            {
                "member_future_booking_days": 25,
                "sport_type": "TENNIS",
                "activities": [
                    {
                        "activity_type": "BOOKING",
                        "discount_percentage": DISCOUNT_PERCENTAGE,
                        "status": True,
                        "slot_id": str(inserted_slot.inserted_id),
                    },
                    {
                        "activity_type": "MATCH",
                        "discount_percentage": DISCOUNT_PERCENTAGE,
                        "status": False,
                        "slot_id": str(inserted_slot.inserted_id),
                    },
                    {
                        "activity_type": "TOURNAMENT",
                        "discount_percentage": DISCOUNT_PERCENTAGE,
                        "status": True,
                        "slot_id": str(inserted_slot.inserted_id),
                    },
                    {
                        "activity_type": "TRAINING",
                        "discount_percentage": DISCOUNT_PERCENTAGE,
                        "status": True,
                        "slot_id": str(inserted_slot.inserted_id),
                    },
                ],
            },
        ],
        "hidden": False,
    }

    inserted_membership = mongodb_client[DBInfo.database][
        CollInfo.memberships
    ].insert_one(membership)
    follower = {
        "club_id": CLUB_ID,
        "player_id": PLAYER_IDS[0],
        "membership_id": str(inserted_membership.inserted_id),
        "memberships": [
            {
                "membership_id": str(inserted_membership.inserted_id),
                "subcription_id": None,
                "start_datetime": 1719784800000,
                "end_datetime": 1722463199999,
            }
        ],
        "following": False,
        "club_coin": 0,
        "notification": {
            "status": True,
            "match_post": True,
            "tournament_post": True,
            "training_post": True,
        },
        "chat_id": None,
        "payment_status": None,
        "next_payment": None,
        "subscribe": True,
        "followDate": {"$date": "2024-07-03T20:19:45.367Z"},
        "credit": 0,
    }
    inserted_follower = mongodb_client[DBInfo.database][CollInfo.followers].insert_one(
        follower
    )

    return {
        "membership_id": str(inserted_membership.inserted_id),
        "follower_id": str(inserted_follower.inserted_id),
        "slot_id": str(inserted_slot.inserted_id),
    }


async def get_expected_discount(slot_id, start_time_value, end_time_value):
    # Calculating the expected discount value for the data we have created
    player_slots_ids = [ObjectId(slot_id)]

    player_slots_map = {
        slot["_id"]: slot
        for slot in mongodb_client[DBInfo.database][CollInfo.slots].find(
            {"_id": {"$in": player_slots_ids}},
            {"_id": {"$toString": "$_id"}, "slot": 1},
        )
    }

    player_slots_map = {
        slot["_id"]: slot
        for slot in mongodb_client[DBInfo.database][CollInfo.slots].find(
            {"_id": {"$in": player_slots_ids}},
            {"_id": {"$toString": "$_id"}, "slot": 1},
        )
    }
    club_timezone = await get_club_timezone(club_id=CLUB_ID)
    time_data = await get_mins_from_timestamp(
        start=start_time_value,
        end=end_time_value,
        timezone=club_timezone,
    )
    start_time = time_data.get("start_time")
    end_time = time_data.get("end_time")
    start_day = time_data.get("start_day")
    end_day = time_data.get("end_day")
    added_mins = time_data.get("added_mins")
    slots = player_slots_map.get(str(slot_id))
    slot_times: List[int] = []
    if slots:
        for slot in slots["slot"]:
            if slot["weekday"] == start_day[:3]:
                slot_start = await hours_to_mins(slot["start_time"])
                slot_end = await hours_to_mins(slot["end_time"])
                if slot_end == 0:
                    slot_end = 1440

            elif slot["weekday"] == end_day[:3] and added_mins == 1440:
                slot_start = added_mins + await hours_to_mins(slot["start_time"])
                slot_end = await hours_to_mins(slot["end_time"]) + added_mins
                if slot_end == 1440:
                    slot_end += 1440
            else:
                continue

            slot_times.extend((slot_start, slot_end))

    # Deleting the test documents for the slots
    mongodb_client[DBInfo.database][CollInfo.followers].delete_one(
        {"_id": ObjectId(slot_id)}
    )

    slot_times = sorted(slot_times)

    # Discount calculation
    overlap_mins = await get_overlap_mins(int(start_time), int(end_time), slot_times)

    base_discount = DISCOUNT_PERCENTAGE
    book_time = (end_time_value - start_time_value) / (60 * 1000)
    return round((base_discount / book_time) * overlap_mins, 2)


@pytest.mark.asyncio
async def test_partial_membership_discount_for_player(setup):
    url = "/club/membership/membership_discount"
    body = {
        "player_ids": PLAYER_IDS,
        "club_id": CLUB_ID,
        "activity_type": ACTIVITY_TYPE,
        "sport_type": "PADEL",
        "start_datetime": START_TIMESTAMP,
        "end_datetime": END_TIMESTAMP,
    }

    response = client.post(url, json=body)

    assert response.status_code == 200
    response_data = response.json()

    # Deleting the test docuements
    mongodb_client[DBInfo.database][CollInfo.memberships].delete_one(
        {"_id": ObjectId(setup.get("membership_id"))}
    )
    mongodb_client[DBInfo.database][CollInfo.followers].delete_one(
        {"_id": ObjectId(setup.get("follower_id"))}
    )
    expected_discount = await get_expected_discount(
        slot_id=setup.get("slot_id"),
        start_time_value=START_TIMESTAMP,
        end_time_value=END_TIMESTAMP,
    )
    assert response_data[PLAYER_IDS[0]] == expected_discount


@pytest.mark.asyncio
async def test_full_membership_discount_for_player(setup):
    url = "/club/membership/membership_discount"

    # Changing the time slots to get full discount
    start = datetime(today.year, today.month, today.day, 10, 0, 0, tzinfo=utc)
    end = datetime(today.year, today.month, today.day, 12, 0, 0, tzinfo=utc)
    START_TIMESTAMP = int(start.timestamp() * 1000)
    END_TIMESTAMP = int(end.timestamp() * 1000)
    body = {
        "player_ids": PLAYER_IDS,
        "club_id": CLUB_ID,
        "activity_type": ACTIVITY_TYPE,
        "sport_type": "PADEL",
        "start_datetime": START_TIMESTAMP,
        "end_datetime": END_TIMESTAMP,
    }
    response = client.post(url, json=body)

    assert response.status_code == 200
    response_data = response.json()

    # Deleting the test docuements
    mongodb_client[DBInfo.database][CollInfo.memberships].delete_one(
        {"_id": ObjectId(setup.get("membership_id"))}
    )
    mongodb_client[DBInfo.database][CollInfo.followers].delete_one(
        {"_id": ObjectId(setup.get("follower_id"))}
    )
    expected_discount = await get_expected_discount(
        slot_id=setup.get("slot_id"),
        start_time_value=START_TIMESTAMP,
        end_time_value=END_TIMESTAMP,
    )
    assert response_data[PLAYER_IDS[0]] == expected_discount
