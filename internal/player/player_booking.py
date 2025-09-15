from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, DefaultDict, Dict, List, Optional, Tuple

import pytz
from bson import ObjectId
from fastapi import status
from pymongo import GEOSPHERE

import database
import internal
import schemas
import utils
from CONSTANTS import (
    COLLECTION_ACTIVITY_TYPE,
    MINIMUM_AVAILABLE_INTERVAL_IN_MILLISECONDS,
    PAYMENT_AND_REFUND_AND_SUBSCRIPTION_STATUS,
    PERMISSION_USER_TYPE,
    RADIUS_IN_KM,
    USER_TYPE,
    CollInfo,
    DBInfo,
)
from database import generate_title_with_activity_and_users_name, mongodb_client
from log import logger
from utils import raise_non_http_exception

## The minimum threshold in milliseconds for the interval to be considered as available.
## If the interval (end_time - start_time) is less than this threshold, then it is discarded.
## 30mins = 1800000 ms
## 1hr = 3600000 ms


async def is_court_slot_available(
    club_id: str, court_id: str, start_datetime: int, end_datetime: int
):
    """Check if the court slot is available or not

    Args:
        club_id (str): club id
        court_id (str): court id
        start_datetime (int): start datetime
        end_datetime (int): end datetime

    Returns:
        bool: True if the court slot is available, False otherwise
    """
    try:
        matched_activity_records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "club_id": club_id,
                    "court_ids": court_id,
                    "start_datetime": {"$lt": end_datetime},
                    "end_datetime": {"$gt": start_datetime},
                },
            )
        )

        return not matched_activity_records

    except Exception as e:
        utils.raise_exception(e=e)


async def slots_within_a_given_day(slot_id: str, given_time: datetime):
    """Get all the slots that are active and match the given day

    Args:
        slot_id (str): id of the slot
        given_time (datetime): given time

    Returns:
        List[Dict]: list of slots that are active and match the given day

    """

    slot = await internal.get_a_slot_from_db(slot_id)
    try:
        assert slot is not None, f"Slot Not Found with id: {slot_id}"

        day = given_time.strftime("%a")
        slots = slot["slot"]
        # list of slots that are active and match the given day
        return [slot for slot in slots if slot["weekday"] == day and slot["status"]]

    except Exception as e:
        utils.raise_exception(e=e)


async def player_slot_interval_to_ms(
    given_time: datetime, intervals: List[Dict], club_timezone: str
):
    """Convert the slot interval to milliseconds

    Args:
        given_time (datetime): given time
        intervals (List[Dict]): list of intervals

    Returns:
        List[Tuple[int, int]]: list of intervals in milliseconds
    """

    try:
        all_intervals_in_ms = []
        for interval in intervals:
            start_hour, start_minute = interval["start_time"].split(":")
            end_hour, end_minute = interval["end_time"].split(":")

            given_time = given_time.replace(tzinfo=None)
            start_time = given_time.replace(
                hour=int(start_hour), minute=int(start_minute)
            )

            # convert the start time to the club timezone
            target_tz = pytz.timezone(club_timezone)

            start_time = target_tz.localize(start_time)

            # convert the start time to UTC
            start_time = utils.convert_timezone_datetime_to_utc_datetime(start_time)
            start_time = utils.UTC_to_ms(start_time)

            if end_hour < start_hour or (
                end_hour == start_hour and end_minute <= start_minute
            ):
                # if the end time is before the start time, then it is the next day
                given_time = given_time + timedelta(days=1)

            end_time = given_time.replace(hour=int(end_hour), minute=int(end_minute))

            # convert the end time to the club timezone
            end_time = target_tz.localize(end_time)

            # convert the end time to UTC
            end_time = utils.convert_timezone_datetime_to_utc_datetime(end_time)
            end_time = utils.UTC_to_ms(end_time)

            all_intervals_in_ms.append((start_time, end_time))

        return all_intervals_in_ms

    except Exception as e:
        utils.raise_exception(e=e)


async def intervals_within_desired_time(
    start_time: int, end_time: int, intervals: List[Tuple[int, int]]
):
    """Get the intervals that are within the desired time

    Args:
        start_time (int): start time in milliseconds
        end_time (int): end time in milliseconds
        intervals (List[Tuple[int, int]]): list of intervals in milliseconds

    Returns:
        List[Tuple[int, int]]: list of intervals that are within the desired time
    """

    try:
        intervals_to_keep = []
        for interval in intervals:
            if interval[0] < end_time and interval[1] > start_time:
                # if the interval is larger than the desired interval or if the interval is partially contained
                # in the desired interval, then chop the interval to fit the desired interval

                if interval[0] < start_time and interval[1] > end_time:
                    intervals_to_keep.append((start_time, end_time))

                elif interval[0] <= start_time and interval[1] <= end_time:
                    intervals_to_keep.append((start_time, interval[1]))

                elif interval[0] >= start_time and interval[1] >= end_time:
                    intervals_to_keep.append((interval[0], end_time))

                else:
                    intervals_to_keep.append(interval)

        return intervals_to_keep

    except Exception as e:
        utils.raise_exception(e=e)


async def preprocess_available_slots_with_prices(
    all_slots: List[Dict],
    all_booked_intervals_in_ms: List[Tuple[int, int]],
    given_time: datetime,
    desired_start_time: int,
    desired_end_time: int,
    club_timezone: str,
):
    """Preprocess the available slots with prices

    Args:
        all_slots (List[Dict]): list of all slots
        all_booked_intervals_in_ms (List[Tuple[int, int]]): list of all booked intervals in milliseconds
        given_time (datetime): given time
        desired_start_time (int): desired start time in milliseconds
        desired_end_time (int): desired end time in milliseconds

    Returns:
        Dict: dictionary of available slots with prices
    """

    # Dictionary to store the available intervals for each slot
    available_intervals_in_ms: DefaultDict = defaultdict()

    # For each slot,
    for slot in all_slots:
        # Get all intervals that are active on the given day
        intervals_to_check = await slots_within_a_given_day(slot["slot_id"], given_time)

        # Convert the intervals to ms
        intervals_in_ms = await player_slot_interval_to_ms(
            given_time, intervals_to_check, club_timezone
        )

        # Get the intervals that are within the desired interval
        desired_intervals_in_ms = await intervals_within_desired_time(
            desired_start_time,
            desired_end_time,
            intervals_in_ms,
        )

        # Minimum interval of 30 minutes.
        desired_intervals_in_ms = [
            item for item in desired_intervals_in_ms if item[1] - item[0] >= 1800000
        ]

        list_of_available_intervals = await utils.chop_overlapping_intervals(
            selected_intervals_in_ms=desired_intervals_in_ms,
            intervals_to_chop_in_ms=all_booked_intervals_in_ms,
        )
        # Add the price and list of available intervals to the dictionary for each slot
        if "interval_prices" not in slot:
            slot["interval_prices"] = []  # Defaulting to an empty list
            logger.warning(
                "interval_prices not available for slot_id {}. Defaulting to empty list.".format(
                    slot["slot_id"]
                )
            )

        available_intervals_in_ms[slot["slot_id"]] = {
            "price": slot["price"],
            "interval_prices": slot["interval_prices"],
            "available_intervals": list_of_available_intervals,
        }

    return available_intervals_in_ms


async def remove_empty_courts_zero_slots(all_courts: List[Dict]):
    """Remove Empty Courts and slots with zero prices

    Args:
        all_courts (List[Dict]): List of All Courts

    Returns:
        all_courts (List[Dict]): List of All Courts
    """

    # Iterate over a copy of all_courts to avoid modifying the list while iterating
    for court in all_courts[:]:
        slots = court.get("available_slots", [])
        minimum_slot_found = False

        # Iterate over a copy of slots to avoid modifying the list while iterating
        for slot in slots[:]:
            interval_prices = slot.get("interval_prices", [])

            # Check if any interval price for the minimum slot duration has a price over 0
            for interval_price in interval_prices:
                duration = interval_price.get("duration")
                if (
                    duration in court.get("slot_duration", [])
                    and interval_price.get("price", 0) > 0
                ):
                    minimum_slot_found = True
                    break  # Found a slot with price over 0 for the minimum slot duration

            if minimum_slot_found:
                # If minimum slot found, no need to check other slots
                break

        if not minimum_slot_found:
            # Remove the court if no slot with price over 0 for the minimum slot duration is found
            all_courts.remove(court)

    return all_courts


async def get_available_slots_with_prices_from_db(
    request_body: schemas.AvailableSlots, season_id=None
):
    """Get all the available slots with prices

    Args:
        request_body (schemas.AvailableSlots): request body
        season_id (str): season object id
    Returns:
        List[Dict]: list of available slots with prices

    """

    try:
        series_activity_ids = []
        if season_id:
            series_game_activitys = await database.get_all_book_court_ordinary_activity_records_for_league_season(
                season_id,
                request_body.start_datetime,
                request_body.end_datetime,
                request_body.court_id,
            )
            series_activity_ids = [
                series_game_activity.get("_id")
                for series_game_activity in series_game_activitys
            ]
        query = {
            "club_id": request_body.club_id,
            "court_ids": request_body.court_id,
            "start_datetime": {"$lt": request_body.end_datetime},
            "end_datetime": {"$gt": request_body.start_datetime},
        }
        if series_activity_ids:
            query["_id"] = {"$nin": series_activity_ids}
        # all intervals that are either partially or fully contained in the requested interval
        all_booked_intervals = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(query)
        )

        all_booked_intervals_in_ms = list(
            map(
                lambda x: (x["start_datetime"], x["end_datetime"]), all_booked_intervals
            )
        )

        # all slots of a court in a price list with price
        all_slots = list(
            mongodb_client[DBInfo.database][CollInfo.prices].find(
                {
                    "club_id": request_body.club_id,
                    "price_list_id": request_body.price_list_id,
                    "court_id": request_body.court_id,
                }
            )
        )

        # get the timezone of the club
        club_timezone = mongodb_client[DBInfo.database][CollInfo.clubs].find_one(
            {"_id": request_body.club_id}, {"timezone": 1}
        )

    except Exception as e:
        utils.raise_exception(e=e)

    if not all_slots:
        logger.info(
            f"No slot prices found for given court_id: {request_body.court_id}, in prices collection"
        )
        return {}

    if not club_timezone:
        utils.raise_exception(
            message=f"No TIMEZONE found for club_id: {request_body.club_id}"
        )

    if club_timezone:
        club_timezone = club_timezone.get("timezone")

    try:
        # convert UTC start timestamp to local timezone timestamp
        # start_time_timestamp = utils.convert_utc_ms_to_timezone_ms(
        #     request_body.start_datetime, club_timezone
        # )
        # convert UTC start timestamp to local timezone datetime object
        start_time = utils.convert_utc_ms_to_timezone_datetime(
            request_body.start_datetime, club_timezone
        )
        # gives the day of the start time
        start_day = start_time.strftime("%a")

        # convert UTC end timestamp to local timezone datetime object
        end_time = utils.convert_utc_ms_to_timezone_datetime(
            request_body.end_datetime, club_timezone
        )
        # gives the end day of the given time
        end_day = end_time.strftime("%a")

        ## For Debugging
        # print(f"\n start_time_timestamp: {start_time_timestamp}")
        # print(f"\n start_time: {start_time}")
        # print(f"\n start_day: {start_day}")
        # print(f"\n end_time_timestamp: {end_time_timestamp}")
        # print(f"\n end_time: {end_time}")
        # print(f"\n end_day: {end_day}")

        # Dictionary to store the available intervals for each slot
        available_intervals_in_ms: DefaultDict = defaultdict()

        # If the start day and end day are the same
        if start_day == end_day:
            # print("\n SAME DAY \n")

            available_intervals_in_ms = await preprocess_available_slots_with_prices(
                all_slots=all_slots,
                all_booked_intervals_in_ms=all_booked_intervals_in_ms,
                given_time=start_time,
                desired_start_time=request_body.start_datetime,
                desired_end_time=request_body.end_datetime,
                club_timezone=club_timezone,
            )

        # If the start day and end day are different
        else:
            # print("\n DIFFERENT DAY \n")

            # end_day_at_00_00_00_datetime = end_time.replace(hour=0, minute=0, second=0)
            # end_day_at_00_00_00 = utils.UTC_to_ms(end_day_at_00_00_00_datetime)

            # print(f"\n end_day_at_00_00_00_datetime: {end_day_at_00_00_00_datetime}")
            # print(f"\n end_day_at_00_00_00: {end_day_at_00_00_00}")

            # Get the available intervals for the first day
            first_day_available_intervals_in_ms = (
                await preprocess_available_slots_with_prices(
                    all_slots=all_slots,
                    all_booked_intervals_in_ms=all_booked_intervals_in_ms,
                    given_time=start_time,
                    desired_start_time=request_body.start_datetime,
                    desired_end_time=request_body.end_datetime,
                    club_timezone=club_timezone,
                )
            )

            # Get the available intervals for the second day
            second_day_available_intervals_in_ms = (
                await preprocess_available_slots_with_prices(
                    all_slots=all_slots,
                    all_booked_intervals_in_ms=all_booked_intervals_in_ms,
                    given_time=end_time,
                    desired_start_time=request_body.start_datetime,
                    desired_end_time=request_body.end_datetime,
                    club_timezone=club_timezone,
                )
            )

            #  Merge the the first day and second day available intervals
            for slot_id, data in first_day_available_intervals_in_ms.items():
                # If the slot is available on both days
                if slot_id in second_day_available_intervals_in_ms:
                    available_intervals_in_ms[slot_id] = {
                        "price": data["price"],
                        "interval_prices": data["interval_prices"],
                        "available_intervals": data["available_intervals"]
                        + second_day_available_intervals_in_ms[slot_id][
                            "available_intervals"
                        ],
                    }
                # If the slot is available only on the first day
                else:
                    available_intervals_in_ms[slot_id] = data

            # Add the slots that are available only on the second day
            for slot_id, data in second_day_available_intervals_in_ms.items():
                # If the slot is available only on the second day
                if slot_id not in available_intervals_in_ms:
                    available_intervals_in_ms[slot_id] = data

    except Exception as e:
        utils.raise_exception(e=e)

    return available_intervals_in_ms


async def format_available_slots_for_response(available_intervals: Dict[str, Dict]):
    """Format the available slots for the response

    Args:
        available_intervals (Dict[str, Dict]): dictionary of available intervals

    Returns:
        List[Dict]: list of available slots
    """

    formatted_available_slots: List[Dict] = []
    for slot_id, slot in available_intervals.items():
        formatted_available_slots.extend(
            {
                "slot_id": slot_id,
                "price": slot["price"],
                "interval_prices": slot["interval_prices"],
                "start_datetime": interval[0],
                "end_datetime": interval[1],
            }
            for interval in slot["available_intervals"]
            if interval[1] - interval[0] >= MINIMUM_AVAILABLE_INTERVAL_IN_MILLISECONDS
        )

    return formatted_available_slots


async def get_all_bookings_by_player_from_db(player_id: str):
    """Get all the bookings that a player is a part of by either being the creator or a player

    Args:
        player_id (str): player id

    Returns:
        List[Dict]: list of bookings of a player
    """

    try:
        all_player_bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                {
                    "activity": "Book Court",
                    "category": "player booking",
                    "creator_type": "players",
                }
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)

    if not all_player_bookings:
        utils.raise_exception(
            message="No player bookings found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    try:
        all_booked_court_activity_records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "activity_type": "Book Court",
                    "players": player_id,
                }
            )
        )

        if not all_booked_court_activity_records:
            utils.raise_exception(
                message="No booked court activity records found",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        all_booked_court_activity_ids = [
            activity_record["activity_id"]
            for activity_record in all_booked_court_activity_records
        ]

        # remove bookings that are not in the activity records (i.e. remove expired/deleted bookings
        # or bookings in which the player is not a part of)
        # and add the recurring activity record ids to the remaining booking
        for booking in all_player_bookings[:]:
            booking["_id"] = str(booking["_id"])
            if str(booking["_id"]) not in all_booked_court_activity_ids:
                all_player_bookings.remove(booking)
            else:
                booking["activity_record_ids"] = []
                for activity_record in all_booked_court_activity_records:
                    if str(booking["_id"]) == activity_record["activity_id"]:
                        booking["activity_record_ids"].append(
                            str(activity_record["_id"])
                        )

        return all_player_bookings

    except Exception as e:
        utils.raise_exception(e=e)


async def create_player_booking_db(
    club_id, request_body: schemas.BookCourt, players: List[str]
):
    """
    Create a Booking.
    Args:
        club_id (str) : ID of club.
        request_body: schemas.BookCourt
        players (Optionl[List[str]]): List of player IDs.

    Returns:
        str: ID of the created booking.
    """

    # Create rule from information
    rule = await utils.make_rule(request_body.recurrent, request_body.start_datetime)

    # Get club timezone
    club_timezone = await database.get_club_name_photo_db(club_id)

    # Check for time overlaps
    if rule:
        time_list = await internal.generate_time_list(
            rule,
            request_body.dict()["stop_datetime"]
            - request_body.dict()["start_datetime"],
            club_timezone.get("timezone", "UTC"),
        )
    else:
        time_list = [
            (
                request_body.dict()["start_datetime"],
                request_body.dict()["stop_datetime"],
            )
        ]
    court_id_lists = [(request_body.dict()["court_ids"], item) for item in time_list]

    pipeline_match = {
        "club_id": club_id,
    }
    overlaps = await internal.overlap_in_time_db(pipeline_match, court_id_lists)

    if overlaps:
        return {
            "overlap": True,
            "created": False,
            "info": "Overlaps with other activities.",
        }

    # Update rule and create new booking
    request_body.recurrent.rule = rule

    # Add title to book court and match only
    if request_body.activity in ["Book Court", "Match"]:
        request_body.title = await generate_title_with_activity_and_users_name(
            request_body.activity, str(request_body.created_by)
        )

    # Create new booking
    out = mongodb_client[DBInfo.database][
        COLLECTION_ACTIVITY_TYPE[request_body.activity]
    ].insert_one(request_body.dict(exclude_none=True))

    # Create activities
    activity_id, activity_list = await internal.create_activity_helper(
        club_id,
        request_body.court_ids,
        request_body.dict(),
        str(out.inserted_id),
        request_body.activity,
        False,
        players,
    )
    return {
        "overlap": False,
        "created": True,
        "info": {
            "book_id": str(out.inserted_id),
            "activity_id": activity_id,
            "activity_list": activity_list,
        },
    }


async def update_payment_status_db(
    booking_id: str, payment_status: PAYMENT_AND_REFUND_AND_SUBSCRIPTION_STATUS
):
    """Update the payment status of a booking in the club_bookings collection

    Args:
        booking_id (str): booking id
        payment_status (PAYMENT_AND_REFUND_AND_SUBSCRIPTION_STATUS): payment status
    """

    try:
        mongodb_client[DBInfo.database][CollInfo.bookings].update_one(
            {"_id": ObjectId(booking_id)},
            {"$set": {"payment_status": payment_status}},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_filtered_clubs_from_db(
    latitude: float,
    longitude: float,
    radius: RADIUS_IN_KM,
    request_body: schemas.ClubFilters,
    current_user_uid: str,
    limit_for_registered: int,
    skip_for_registered: int,
    limit_for_non_registered: int,
    skip_for_non_registered: int,
):
    # flake8: noqa: C901
    """Get filtered clubs from the database

    Args:
        latitude (float): latitude of the user
        longitude (float): longitude of the user
        request_body (schemas.ClubFilters): request body
        current_user_uid (str): current user uid
        limit (int): no. of documents to be shown from the beginning
        skip (int): no. of documents to be skipped from the beginning

    Returns:
        List[Dict]: list of filtered clubs

    """
    # Create indexes for the clubs and locations collection if not already created
    mongodb_client[DBInfo.database][CollInfo.clubs].create_index([("loc", GEOSPHERE)])
    # mongodb_client[DBInfo.database][CollInfo.locations].create_index(
    #     [("loc", GEOSPHERE)]
    # )

    # Convert radius to int
    int_radius = int(radius)

    # Get the sports and court type filters
    sports_filter = request_body.dict()["sport"]
    court_filter = request_body.dict()["court_type"]

    # Query to get all clubs within the radius
    query = {
        "loc": {
            "$nearSphere": {
                "$geometry": {
                    "type": "Point",
                    "coordinates": [latitude, longitude],
                },
                "$maxDistance": int_radius * 1000,
            }
        },
        "parent_club_info.stand_alone": {"$ne": False},
        "removed": {"$ne": True},
    }

    if sports_filter:
        query["sports_available.sports_filter"] = {"$all": sports_filter}

    if court_filter:
        query["number_of_courts.courts_filter"] = {"$all": court_filter}

    # Get all clubs within the radius
    try:
        all_clubs = list(
            mongodb_client[DBInfo.database][CollInfo.clubs]
            .find(
                query,
                {
                    "_id": 1,
                    "name": 1,
                    "short_name": 1,
                    "photo_url": 1,
                    "timezone": 1,
                    "loc": 1,
                    "address": 1,
                    "postal_code": 1,
                    "city": 1,
                    "state": 1,
                    "country": 1,
                    "about_the_hall": 1,
                    "sports_available": 1,
                    "number_of_courts": 1,
                    "permissions": 1,
                    "banner_images_url": 1,
                },
                limit=limit_for_registered,
                skip=skip_for_registered,
            )
            .sort([("loc", -1)])
        )

    except Exception as e:
        utils.raise_exception(e=e)

    if all_clubs:
        # Get club ids of all clubs
        club_ids = [str(club["_id"]) for club in all_clubs]

        # List of Followers of current user
        followers = [
            schemas.Follower(club_id=club_id, player_id=current_user_uid)
            for club_id in club_ids
        ]

        # Get info of all followers
        follower_infos = await internal.get_status_info_of_all_followers_from_db(
            request_body=followers
        )

        follower_dict = {
            follower_info["club_id"]: follower_info["following"]
            for follower_info in follower_infos
        }

        # Add following and distance_in_km fields to all clubs
        for club in all_clubs:
            club["_id"] = str(club["_id"])
            # follower_info = await internal.get_status_info_of_a_follower_from_db(
            #     request_body=schemas.Follower(
            #         club_id=club["_id"], player_id=current_user_uid
            #     )
            # )
            club_latitude = club.get("loc", 0)
            club_latitude = (
                club_latitude if club_latitude == 0 else club_latitude["coordinates"][1]
            )
            club_longitude = club.get("loc", 0)
            club_longitude = (
                club_longitude
                if club_longitude == 0
                else club_longitude["coordinates"][0]
            )

            # club["following"] = follower_info["following"]
            club["following"] = follower_dict[club["_id"]]
            club["distance_in_km"] = await utils.distance_between_two_coordinates(
                player_latitude=latitude,
                player_longitude=longitude,
                club_latitude=club_latitude,
                club_longitude=club_longitude,
            )

        # remove following clubs
        for club in all_clubs[:]:
            if club["following"] is True:
                all_clubs.remove(club)

    else:
        all_clubs = []

    # Query to get all centres within the radius
    # query_for_centers = {
    #     "loc": {
    #         "$nearSphere": {
    #             "$geometry": {
    #                 "type": "Point",
    #                 "coordinates": [longitude, latitude],
    #             },
    #             "$maxDistance": int_radius * 1000,
    #         }
    #     },
    # }

    # if sports_filter:
    #     query_for_centers["gameType"] = {"$in": sports_filter}

    # if court_filter:
    #     return all_clubs

    # try:
    #     # Get all centres within the radius
    #     all_centers = list(
    #         mongodb_client[DBInfo.database][CollInfo.locations].find(
    #             query_for_centers,
    #             {
    #                 "_id": 1,
    #                 "name": 1,
    #                 "gameType": 1,
    #                 "loc": 1,
    #                 "address": 1,
    #             },
    #             limit=limit_for_non_registered,
    #             skip=skip_for_non_registered,
    #         ).sort([("loc", -1)])
    #     )

    # except Exception as e:
    #     utils.raise_exception(e=e)

    # if all_centers:
    #     # mongodb_id to query favoritecenters and locations collection for non-registered clubs
    #     mongodb_id = await database.get_player_user_mongodb_id(
    #         player_id=current_user_uid
    #     )
    #     mongodb_id = mongodb_id.get("_id", None)

    #     if not mongodb_id:
    #         utils.raise_exception(
    #             message="MongoDB id not found for player",
    #             path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
    #         )

    #     # Get favorite centers of player
    #     favorite_centers = list(
    #         mongodb_client[DBInfo.database][CollInfo.favoritecenters].find(
    #             {"userId": mongodb_id}, {"_id": 0}
    #         )
    #     )

    #     # Remove favorite centers from all centers
    #     if favorite_centers:
    #         for favorite_center in favorite_centers:
    #             for center in all_centers[:]:
    #                 center["_id"] = str(center["_id"])
    #                 if center["_id"] == favorite_center["centerId"]:
    #                     all_centers.remove(center)

    #     # Add distance_in_km and following field to all centers
    #     for center in all_centers:
    #         center["mongodb_id"] = str(center["_id"])
    #         center["_id"] = None
    #         center["following"] = False
    #         center_latitude = center.get("loc", 0)
    #         center_latitude = (
    #             center_latitude
    #             if center_latitude == 0
    #             else center_latitude["coordinates"][1]
    #         )
    #         center_longitude = center.get("loc", 0)
    #         center_longitude = (
    #             center_longitude
    #             if center_longitude == 0
    #             else center_longitude["coordinates"][0]
    #         )
    #         center["distance_in_km"] = await utils.distance_between_two_coordinates(
    #             player_latitude=latitude,
    #             player_longitude=longitude,
    #             club_latitude=center_latitude,
    #             club_longitude=center_longitude,
    #         )

    #     # Remove duplicate centers
    #     if all_clubs:
    #         for club in all_clubs:
    #             for center in all_centers[:]:
    #                 if club.get("location_id") == center["mongodb_id"]:
    #                     all_centers.remove(center)
    #                     break
    # else:
    #     all_centers = []

    all_centers: List[str] = []
    # Combine nearby clubs and centers
    if not all_clubs and not all_centers:
        return []

    combined_clubs = all_clubs + all_centers
    # Sort clubs and centers by distance_in_km
    return sorted(combined_clubs, key=lambda k: k["distance_in_km"])  # type: ignore


async def get_searched_clubs_from_db(
    search_club_name: str,
    latitude: float,
    longitude: float,
    radius: Optional[RADIUS_IN_KM],
    request_body: schemas.ClubFilters,
    current_user_uid: str,
    limit_for_registered: int,
    skip_for_registered: int,
    limit_for_non_registered: int,
    skip_for_non_registered: int,
    search_by_city: bool = False,
):  # sourcery skip: remove-redundant-if
    """Get searched clubs from the database

    Args:
        search_club_name (str): name of the club to be searched
        latitude (float): latitude of the user
        longitude (float): longitude of the user
        request_body (schemas.ClubFilters): request body
        current_user_uid (str): current user uid
        limit (int): no. of documents to be shown from the beginning
        skip (int): no. of documents to be skipped from the beginning
        search_by_city: (bool): search by city
    Returns:
        List[Dict]: list of searched clubs
        total_clubs (int): total no. of clubs that satisfy the given query
    """

    # Create indexes for clubs and locations collection if not present
    mongodb_client[DBInfo.database][CollInfo.clubs].create_index(
        "name", name="name_index"
    )
    mongodb_client[DBInfo.database][CollInfo.clubs].create_index([("loc", GEOSPHERE)])
    # mongodb_client[DBInfo.database][CollInfo.locations].create_index(
    #     [("loc", GEOSPHERE)]
    # )

    # Get the sports and court filters
    sports_filter = request_body.dict()["sport"]
    court_filter = request_body.dict()["court_type"]

    # Query for getting all clubs within the radius
    query: Dict[str, Any] = {
        "removed": {"$ne": True},
    }
    city_query: Dict[str, Any] = {
        "removed": {"$ne": True},
    }
    if search_club_name is not None:
        query["name"] = {"$regex": search_club_name, "$options": "i"}
        city_query["city"] = {"$regex": search_club_name, "$options": "i"}
    if radius is not None:
        int_radius = int(radius)
        query["loc"] = {
            "$geoWithin": {
                "$center": [[latitude, longitude], int_radius * 1000],
            }
        }

    if sports_filter:
        query["sports_available.sports_filter"] = {"$all": sports_filter}

    if court_filter:
        query["number_of_courts.courts_filter"] = {"$all": court_filter}

    final_query = query
    if search_by_city:
        final_query = {"$or": [query, city_query]}

    final_query["parent_club_info.stand_alone"] = {"$ne": False}
    # Get all clubs within the radius
    try:
        # count the total no. of clubs that satisfy the given query
        total_clubs = mongodb_client[DBInfo.database][CollInfo.clubs].count_documents(
            final_query
        )

        all_clubs = list(
            mongodb_client[DBInfo.database][CollInfo.clubs]
            .find(
                final_query,
                {
                    "_id": 1,
                    "name": 1,
                    "short_name": 1,
                    "photo_url": 1,
                    "timezone": 1,
                    "currency": 1,
                    "loc": 1,
                    "address": 1,
                    "postal_code": 1,
                    "city": 1,
                    "state": 1,
                    "country": 1,
                    "about_the_hall": 1,
                    "sports_available": 1,
                    "number_of_courts": 1,
                    "permissions": 1,
                    "banner_images_url": 1,
                },
                limit=limit_for_registered,
                skip=skip_for_registered,
            )
            .sort([("loc", -1)])
        )

    except Exception as e:
        utils.raise_exception(e=e)

    if all_clubs:
        # Get club ids of all clubs
        club_ids = [str(club["_id"]) for club in all_clubs]

        # List of Followers of current user
        followers = [
            schemas.Follower(club_id=club_id, player_id=current_user_uid)
            for club_id in club_ids
        ]

        # Get info of all followers
        follower_infos = await internal.get_status_info_of_all_followers_from_db(
            request_body=followers
        )

        follower_dict = {
            follower_info["club_id"]: follower_info["following"]
            for follower_info in follower_infos
        }

        # Add distance_in_km and following field to all clubs
        for club in all_clubs:
            club["_id"] = str(club["_id"])

            # follower_info = await internal.get_status_info_of_a_follower_from_db(
            #     request_body=schemas.Follower(
            #         club_id=club["_id"], player_id=current_user_uid
            #     )
            # )

            club_latitude = club.get("loc", 0)
            club_latitude = (
                club_latitude if club_latitude == 0 else club_latitude["coordinates"][1]
            )
            club_longitude = club.get("loc", 0)
            club_longitude = (
                club_longitude
                if club_longitude == 0
                else club_longitude["coordinates"][0]
            )
            # club["following"] = follower_info["following"]
            club["following"] = follower_dict[club["_id"]]
            club["distance_in_km"] = await utils.distance_between_two_coordinates(
                player_latitude=latitude,
                player_longitude=longitude,
                club_latitude=club_latitude,
                club_longitude=club_longitude,
            )

    else:
        all_clubs = []

    # # Query for getting all centers within the radius
    # query_for_centers: Dict[str, Any] = {}

    # if search_club_name is not None:
    #     query_for_centers["name"] = {"$regex": search_club_name, "$options": "i"}

    # if radius is not None:
    #     int_radius = int(radius)
    #     query_for_centers["loc"] = {
    #         "$nearSphere": {
    #             "$geometry": {
    #                 "type": "Point",
    #                 "coordinates": [longitude, latitude],
    #             },
    #             "$maxDistance": int_radius * 1000,
    #         }
    #     }

    # if sports_filter:
    #     query_for_centers["gameType"] = {"$in": sports_filter}

    # if court_filter:
    #     return all_clubs

    # Get all centres within the radius
    # try:
    #     all_centers = list(
    #         mongodb_client[DBInfo.database][CollInfo.locations].find(
    #             query_for_centers,
    #             {
    #                 "_id": 1,
    #                 "name": 1,
    #                 "gameType": 1,
    #                 "loc": 1,
    #                 "address": 1,
    #             },
    #             limit=limit_for_non_registered,
    #             skip=skip_for_non_registered,
    #         ).sort([("loc", -1)])
    #     )

    # except Exception as e:
    #     utils.raise_exception(e=e)

    all_centers: List[str] = []

    # if all_centers:
    #     # mongodb_id to query favoritecenters and locations collection for non-registered clubs
    #     mongodb_id = await database.get_player_user_mongodb_id(
    #         player_id=current_user_uid
    #     )
    #     if mongodb_id:
    #         mongodb_id = mongodb_id.get("_id", None)

    #     if not mongodb_id:
    #         utils.raise_exception(
    #             message="MongoDB id not found for player",
    #             path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
    #         )

    #     # Add distance_in_km  and following field to all centers
    #     for center in all_centers:
    #         center["mongodb_id"] = str(center["_id"])
    #         center["_id"] = None
    #         center["following"] = False
    #         center_latitude = center.get("loc", 0)
    #         center_latitude = (
    #             center_latitude
    #             if center_latitude == 0
    #             else center_latitude["coordinates"][1]
    #         )
    #         center_longitude = center.get("loc", 0)
    #         center_longitude = (
    #             center_longitude
    #             if center_longitude == 0
    #             else center_longitude["coordinates"][0]
    #         )
    #         center["distance_in_km"] = await utils.distance_between_two_coordinates(
    #             player_latitude=latitude,
    #             player_longitude=longitude,
    #             club_latitude=center_latitude,
    #             club_longitude=center_longitude,
    #         )

    #     # Remove duplicate centers
    #     if all_clubs:
    #         for club in all_clubs:
    #             for center in all_centers[:]:
    #                 if club.get("location_id") == center["mongodb_id"]:
    #                     all_centers.remove(center)
    #                     break
    # else:
    #     all_centers = []

    # Combine nearby clubs and centers
    if not all_clubs and not all_centers:
        return [], 0

    combined_clubs = all_clubs + all_centers

    ## Sort clubs and centers by distance_in_km
    return sorted(combined_clubs, key=lambda k: k["distance_in_km"]), total_clubs  # type: ignore


async def get_searched_clubs_without_radius_from_db(
    search_club_name: Optional[str],
    request_body: schemas.ClubFilters,
    limit: int,
    skip: int,
):  # sourcery skip: remove-redundant-if
    """Get searched clubs from the database

    Args:
        search_club_name (str): name of the club to be searched
        latitude (float): latitude of the user
        longitude (float): longitude of the user
        request_body (schemas.ClubFilters): request body
        limit (int): no. of documents to be shown from the beginning
        skip (int): no. of documents to be skipped from the beginning

    Returns:
        List[Dict]: list of searched clubs
        total_clubs (int): total no. of clubs that satisfy the given query
    """

    # Get the sports and court filters
    sports_filter = request_body.dict()["sport"]
    court_filter = request_body.dict()["court_type"]

    # Query for getting all clubs
    query: Dict[str, Any] = {
        "removed": {"$ne": True},
    }

    if search_club_name is not None:
        # Create indexes for clubs and locations collection if not present
        mongodb_client[DBInfo.database][CollInfo.clubs].create_index(
            "name", name="name_index"
        )

        query["name"] = {"$regex": search_club_name, "$options": "i"}

    if sports_filter:
        query["sports_available.sports_filter"] = {"$all": sports_filter}

    if court_filter:
        query["number_of_courts.courts_filter"] = {"$all": court_filter}

    # Get all clubs within the radius
    try:
        # count the total no. of clubs that satisfy the given query
        total_clubs = mongodb_client[DBInfo.database][CollInfo.clubs].count_documents(
            query
        )

        all_clubs = list(
            mongodb_client[DBInfo.database][CollInfo.clubs]
            .find(
                query,
                {
                    "_id": 1,
                    "name": 1,
                    "photo_url": 1,
                    "timezone": 1,
                    "currency": 1,
                    "loc": 1,
                    "address": 1,
                    "postal_code": 1,
                    "city": 1,
                    "state": 1,
                    "country": 1,
                    "about_the_hall": 1,
                    "sports_available": 1,
                    "number_of_courts": 1,
                    "about_the_hall": 1,
                },
                limit=limit,
                skip=skip,
            )
            .sort([("loc", -1)])
        )

    except Exception as e:
        utils.raise_exception(e=e)

    if not all_clubs:
        all_clubs = []

    ## Sort clubs and total no. of clubs
    return all_clubs, total_clubs  # type: ignore


# async def get_filtered_clubs_from_db(
#     latitude: float,
#     longitude: float,
#     radius: RADIUS_IN_KM,
#     request_body: schemas.ClubFilters,
#     current_user_uid: str,
#     limit: int,
#     skip: int,
# ):
#     """Get filtered clubs from the database

#     Args:
#         latitude (float): latitude of the user
#         longitude (float): longitude of the user
#         request_body (schemas.ClubFilters): request body
#         current_user_uid (str): current user uid
#         limit (int): no. of documents to be shown from the beginning
#         skip (int): no. of documents to be skipped from the beginning

#     Returns:
#         List[Dict]: list of filtered clubs

#     """

#     mongodb_client[DBInfo.database][CollInfo.clubs].create_index([("loc", GEOSPHERE)])
#     int_radius = int(radius)
#     sports_filter = request_body.dict()["sport"]
#     court_filter = request_body.dict()["court_type"]

#     query = {
#         "loc": {
#             "$nearSphere": {
#                 "$geometry": {
#                     "type": "Point",
#                     "coordinates": [longitude, latitude],
#                 },
#                 "$maxDistance": int_radius * 1000,
#             }
#         },
#     }

#     if sports_filter is not None:
#         query["sports_available.sports_filter"] = {"$all": sports_filter}

#     if court_filter is not None:
#         query["number_of_courts.courts_filter"] = {"$all": court_filter}

#     # Get all clubs within the radius
#     try:
#         all_clubs = list(
#             mongodb_client[DBInfo.database][CollInfo.clubs].find(
#                 query,
#                 {
#                     "_id": 1,
#                     "name": 1,
#                     "photo_url": 1,
#                     "timezone": 1,
#                     "loc": 1,
#                     "address": 1,
#                     "postal_code": 1,
#                     "city": 1,
#                     "state": 1,
#                     "country": 1,
#                     "opening_hours": 1,
#                     "sports_available": 1,
#                     "number_of_courts": 1,
#                 },
#                 limit=limit,
#                 skip=skip,
#             )
#         )

#     except Exception as e:
#         utils.raise_exception(e=e)

#     for club in all_clubs:
#         club["_id"] = str(club["_id"])
#         follower_info = await internal.get_status_info_of_a_follower_from_db(
#             request_body=schemas.Follower(
#                 club_id=club["_id"], player_id=current_user_uid
#             )
#         )
#         club_latitude = club.get("loc", 0)
#         club_latitude = (
#             club_latitude if club_latitude == 0 else club_latitude["coordinates"][1]
#         )
#         club_longitude = club.get("loc", 0)
#         club_longitude = (
#             club_longitude if club_longitude == 0 else club_longitude["coordinates"][0]
#         )

#         club["following"] = follower_info["following"]
#         club["distance_in_km"] = await utils.distance_between_two_coordinates(
#             player_latitude=latitude,
#             player_longitude=longitude,
#             club_latitude=club_latitude,
#             club_longitude=club_longitude,
#         )

#     return all_clubs


# async def get_searched_clubs_from_db(
#     search_club_name: str,
#     latitude: float,
#     longitude: float,
#     radius: Optional[RADIUS_IN_KM],
#     request_body: schemas.ClubFilters,
#     current_user_uid: str,
#     limit: int,
#     skip: int,
# ):  # sourcery skip: remove-redundant-if
#     """Get searched clubs from the database

#     Args:
#         search_club_name (str): name of the club to be searched
#         latitude (float): latitude of the user
#         longitude (float): longitude of the user
#         request_body (schemas.ClubFilters): request body
#         current_user_uid (str): current user uid
#         limit (int): no. of documents to be shown from the beginning
#         skip (int): no. of documents to be skipped from the beginning
#     """

#     mongodb_client[DBInfo.database][CollInfo.clubs].create_index(
#         "name", name="name_index"
#     )
#     mongodb_client[DBInfo.database][CollInfo.clubs].create_index([("loc", GEOSPHERE)])
#     sports_filter = request_body.dict()["sport"]
#     court_filter = request_body.dict()["court_type"]

#     query: Dict[str, Any] = {}

#     if search_club_name is not None:
#         query["name"] = {"$regex": search_club_name, "$options": "i"}

#     if radius is not None:
#         int_radius = int(radius)
#         query["loc"] = {
#             "$nearSphere": {
#                 "$geometry": {
#                     "type": "Point",
#                     "coordinates": [longitude, latitude],
#                 },
#                 "$maxDistance": int_radius * 1000,
#             }
#         }

#     if sports_filter is not None:
#         query["sports_available.sports_filter"] = {"$all": sports_filter}

#     if court_filter is not None:
#         query["number_of_courts.courts_filter"] = {"$all": court_filter}

#     # Get all clubs within the radius
#     try:
#         all_clubs = list(
#             mongodb_client[DBInfo.database][CollInfo.clubs].find(
#                 query,
#                 {
#                     "_id": 1,
#                     "name": 1,
#                     "photo_url": 1,
#                     "timezone": 1,
#                     "loc": 1,
#                     "address": 1,
#                     "postal_code": 1,
#                     "city": 1,
#                     "state": 1,
#                     "country": 1,
#                     "opening_hours": 1,
#                     "sports_available": 1,
#                     "number_of_courts": 1,
#                 },
#                 limit=limit,
#                 skip=skip,
#             )
#         )

#     except Exception as e:
#         utils.raise_exception(e=e)

#     for club in all_clubs:
#         club["_id"] = str(club["_id"])
#         follower_info = await internal.get_status_info_of_a_follower_from_db(
#             request_body=schemas.Follower(
#                 club_id=club["_id"], player_id=current_user_uid
#             )
#         )

#         club_latitude = club.get("loc", 0)
#         club_latitude = (
#             club_latitude if club_latitude == 0 else club_latitude["coordinates"][1]
#         )
#         club_longitude = club.get("loc", 0)
#         club_longitude = (
#             club_longitude if club_longitude == 0 else club_longitude["coordinates"][0]
#         )

#         club["following"] = follower_info["following"]
#         club["distance_in_km"] = await utils.distance_between_two_coordinates(
#             player_latitude=latitude,
#             player_longitude=longitude,
#             club_latitude=club_latitude,
#             club_longitude=club_longitude,
#         )

#     return all_clubs


async def add_players_to_booking(
    request_body: schemas.PlayerBookCourt, club_id, user, transaction_required
):
    """
    Add players to a court booking and handle related operations.

    Args:
        request_body (schemas.PlayerBookCourt): The request body containing player booking details.
        club_id (str): The ID of the club where the booking is made.
        user: The user information making the booking.
        transaction_required: flag for add transaction to the booking

    Returns:
        dict: A dictionary containing the status, success, message, and user details.
    """

    user_type: USER_TYPE = user[1]["user_type"]
    user_info = await database.get_user_types_id_name_photo(
        user[0], PERMISSION_USER_TYPE[user_type]
    )

    if not request_body.discount_code and request_body.code:
        request_body.discount_code = request_body.code

    club_info = await database.get_club_full_info_from_db(id=club_id)
    player_request_body = schemas.BookCourt(
        activity="Book Court",
        category="player booking",
        creator_type="players",
        created_by=user[0],
        title=f"Book Court by {user_type}: {user_info['name']}",
        total_price=request_body.total_price,
        discount=request_body.discount,
        code=None,
        info=request_body.info,
        payment_status=request_body.payment_status,
        court_ids=request_body.court_ids,
        start_datetime=request_body.start_datetime,
        stop_datetime=request_body.stop_datetime,
        recurrent=schemas.Recurrent(status=False),
        booking_type=request_body.booking_type,
        player_activity_id=request_body.player_activity_id,
        open_match=request_body.open_match,
        cancellation={
            "cancellation_period": club_info.get(
                "default_cancellation_time_booking", 21600000
            )
        },
    )

    # check if creator is included in players array or not
    if user[0] in request_body.players:
        utils.raise_exception(
            message="Please EXCLUDE yourself from the players array!. As a creator of this booking, you are already included in the booking.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # check if players array contains duplicate player ids or not
    if len(request_body.players) != len(list(set(request_body.players))):
        utils.raise_exception(
            message="Please make sure there are no duplicate player ids in the players array!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # add creator to players array
    all_players = request_body.players + [user[0]]

    # check if players exist in players collection or not
    players_exist = await database.check_player_user_ids_exist(all_players)
    logger.info(
        f"Path: {utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno} \nAll players in player booking: {all_players}, \nPlayer exists: {players_exist}"
    )

    transaction_info = None
    is_for_split = False
    if transaction_required and player_request_body.discount != 100:
        if request_body.transaction_id:
            transaction_info = await database.get_transaction_info(
                request_body.transaction_id
            )
            if transaction_info is None:
                utils.raise_exception(
                    message=f"Transaction info not found in database for: {request_body.transaction_id}",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )
        else:
            utils.raise_exception(
                message=f"Transaction id is none. Transaction id must be provided.",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        try:
            if transaction_info:
                player_request_body.payment_status = transaction_info["status"]
        except Exception as e:
            utils.raise_exception(e=e)
        if transaction_info:
            is_for_split = transaction_info.get("isForSplit", False)
        if transaction_info and transaction_info["status"] not in [
            "PAYMENT_SUCCESS",
            "PAYMENT_HOLD",
        ]:
            utils.raise_exception(
                message=f"Can't create booking because payment status is: {transaction_info['status']} ",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

    if players_exist:
        (
            activity_record,
            activity,
            access_code,
        ) = await database.insert_activity_and_activity_record_checking_overlap(
            player_request_body.dict(), club_id, None, all_players
        )

    else:
        utils.raise_exception(
            message="Some players ID do NOT exist! Please check the ids in players array",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    class Object:
        modified_count: int

    updated_transaction = Object()
    updated_transaction.modified_count = 0

    if transaction_required and player_request_body.discount != 100:
        updated_transaction = await database.update_transaction_info(
            str(request_body.transaction_id),
            str(activity_record.upserted_id),
            str(activity.inserted_id),
        )
    updated_discount = Object()
    updated_discount.modified_count = 0

    if request_body.discount_code:
        updated_discount = await database.increase_discount_code_usage(
            club_id=club_id, discount_code=str(request_body.discount_code)
        )

    # Updating the amount based on discount value
    amount = player_request_body.total_price
    if updated_discount.modified_count > 0:
        amount = (
            player_request_body.total_price
            - (player_request_body.total_price * player_request_body.discount) / 100
        )

    # Get user mongodb id
    user_mongo_id = await database.get_player_user_info_db(player_id=user[0])
    if user_mongo_id is None:
        utils.raise_exception(
            message=f"User Not Found with id: {user[0]}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Creating activity joins documents for all players
    position = None
    game_lead = None
    if request_body.booking_type == "OPEN_MATCH":
        position = 0

    for player in all_players:
        game_lead = None
        payment_status = "PAYMENT_SUCCESS"
        if not transaction_required:
            payment_status = "PENDING"
        elif transaction_info:
            payment_status = transaction_info.get("status")
            if player_request_body.discount == 100:
                payment_status = "PAYMENT_SUCCESS"

        if type(position) == int:
            position += 1
            game_lead = position == 1

        activity_join_info = {
            "club_id": club_id,
            "activity_record_id": str(activity_record.upserted_id),
            "activity_id": str(activity.inserted_id),
            "activity": "Book Court",
            "player_ids": [player],
            "team": False,
            "game_lead": game_lead,
            "position": position,
            "payment_method": "PAY LATER",
            "payment_status": payment_status,
            "amount": amount,
            "join_request": "ACCEPTED",
            "waiting": False,
            "invited": False,
            "removed": False,
            "fully_paid": False,
        }
        player_info = None
        if user[0] != player:
            player_info = await database.get_user_info_for_event_db(
                user_id=player, user_type="PLAYER"
            )
        activity_join_data = await database.insert_one_players_to_activity_joins_db(
            activity_join_info
        )
        if player_info:
            player_info["activity_join_id"] = str(activity_join_data.inserted_id)
        try:
            await internal.create_event_logs_from_activity_record_id(
                club_id=club_id,
                event_type="PLAYER_BOOKING",
                source_title=f"Book Court by {user_type}: {user_info['name']}",
                activity_record_id=(
                    str(activity_record.upserted_id) if activity_record else ""
                ),
                source_type="Book Court",
                source_sub_type="player booking",
                logged_in_user=user,
                update_detail=None,
                description=f"Book Court by {user_type}: {user_info['name']}",
                impacted_users_detail=[player_info] if player_info else [],
            )
        except Exception as e:
            raise_non_http_exception(e=e)

    if request_body.booking_type == "OPEN_MATCH" and is_for_split:
        try:
            # Create chat channel for split payment and Open Match

            chat_name = f"{club_info.get('name', '')} - {datetime.fromtimestamp(request_body.start_datetime/1000, pytz.timezone(club_info['timezone'])).strftime('%d %b')}"
            player_infos = await database.get_players_info_for_notification(
                player_ids=all_players
            )
            chat_player_ids_list_of_dicts = []
            for p_dict in player_infos:
                chat_player_ids_list_of_dicts.append(
                    {
                        "userId": p_dict["userId"],
                        "name": p_dict["name"],
                        "image": p_dict["imageUrl"],
                    },
                )
            await database.create_chatchannel_doc_db(
                chatchannels_doc={
                    "_id": ObjectId(activity_record.upserted_id),
                    "name": chat_name,
                    "image": club_info.get("photo_url", ""),
                    "gameType": "book court",
                    "chatType": "group",
                    "participants": chat_player_ids_list_of_dicts,
                }
            )
            # Add player to chat channel
            # await database.update_chatchannel_player_infos_db(
            #     str(activity_record.upserted_id), chat_player_ids_list_of_dicts
            # )
        except Exception as e:
            logger.info(f"Could not create chat channel. Error: {e}")
            pass

    # Send email to the player about the confirmation
    if transaction_required and user_mongo_id["email"]:
        if not club_info:
            utils.raise_exception(
                message=f"Club Not Found with id: {club_id}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        transaction_info_final = {}
        # Transaction Info
        if request_body.transaction_id:
            transaction_info_final = await database.get_transaction_info(
                request_body.transaction_id
            )
            if not transaction_info_final:
                utils.raise_exception(
                    message=f"Transaction info not found in database for: {request_body.transaction_id}",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )

        # Court ID Names
        court_ids_name_str = await internal.get_a_court_from_db(
            request_body.court_ids[0] if request_body.court_ids else ""
        )

        confirmation_mail = await internal.generate_booking_confirmation_mail(
            activity_start_datetime=player_request_body.start_datetime,
            activity_end_datetime=player_request_body.stop_datetime,
            club_timezone=club_info.get("timezone"),
            court_names=court_ids_name_str.get("name") if court_ids_name_str else "",
            code_qt=access_code or "",
            player_name=user_mongo_id.get("name"),
            player_email=user_mongo_id.get("email"),
            payment_total_cost=str(transaction_info_final.get("amount", ""))
            + " "
            + transaction_info_final.get("currency", ""),
            # payment_method = ,
            payment_datetime=transaction_info_final.get("createdAt", ""),
            # payment_cancellation_policy = ,
            club_message=club_info.get("email_section", ""),
            club_name=club_info.get("name"),
            club_address=club_info.get("address", ""),
            club_phone_number=club_info.get("phone_number", ""),
            club_email=club_info.get("email"),
            club_organisation_no=club_info.get("organisation_no", ""),
        )
        _ = await internal.send_mail(mail=confirmation_mail)

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Booked court successfully by player",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "club_id": club_id,
            "booked_by": user[0],
            "book_id": str(activity.inserted_id),
            "activity_id": str(activity_record.upserted_id),
            "door_code": access_code,
            "transaction_accepted": (
                (updated_transaction.modified_count > 0)
                if updated_transaction
                else False
            ),
            "discount_code_accepted": (
                (updated_discount.modified_count > 0)
                if request_body.discount_code
                else False
            ),
            "access_code": access_code,
        },
    }


async def check_for_overlaps(club_id, activity_record_info):
    return list(
        mongodb_client[DBInfo.database][CollInfo.activity_records].find(
            {
                "club_id": club_id,
                "court_ids": {"$in": activity_record_info["court_ids"]},
                "$or": [
                    {
                        "start_datetime": {"$lt": activity_record_info["end_datetime"]},
                        "end_datetime": {"$gt": activity_record_info["start_datetime"]},
                    },
                    {
                        "start_datetime": {
                            "$lt": activity_record_info["start_datetime"]
                        },
                        "end_datetime": {"$gt": activity_record_info["end_datetime"]},
                    },
                    {
                        "start_datetime": activity_record_info["start_datetime"],
                        "end_datetime": {"$gt": activity_record_info["end_datetime"]},
                    },
                    {
                        "start_datetime": {
                            "$lt": activity_record_info["start_datetime"]
                        },
                        "end_datetime": activity_record_info["end_datetime"],
                    },
                ],
            },
            {
                "_id": 0,
                "activity_record_id": {"$toString": "$_id"},
                "start_datetime": 1,
                "end_datetime": 1,
                "court_ids": 1,
            },
        )
    )
