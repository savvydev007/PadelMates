import copy
import datetime
import uuid
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional

import pytz
from bson.objectid import ObjectId
from dateutil.rrule import rrulestr
from fastapi import Request
from intervaltree import Interval
from pymongo import UpdateMany, UpdateOne

import database
import external_endpoint
import internal
import schemas
import utils
from CONSTANTS import (
    ACTIVITY_RECORD_ACTIVITY_TYPE,
    ACTIVITY_TYPE,
    COLLECTION_ACTIVITY_TYPE,
    DEFAULT_LEVEL_SYSTEM,
    NOTIFICATION_PAYLOAD_ACTIVITY_TYPE,
    NOTIFICATION_PAYLOAD_MATCH_TYPE,
    CollInfo,
    DBInfo,
)
from database import get_basic_user_info, mongodb_client
from log import logger
from schemas.generic import ObjectIdStr
from utils import raise_non_http_exception


async def get_dst_difference(utc_time_ms, timezone_str):
    """
    Get DST difference.
    """
    # Convert UTC time in milliseconds to a datetime object
    utc_datetime = datetime.datetime.utcfromtimestamp(utc_time_ms / 1000.0)

    # Convert to the club timezone
    local_timezone = pytz.timezone(timezone_str)
    local_datetime = pytz.utc.localize(utc_datetime).astimezone(local_timezone)

    # Check if the datetime is in daylight saving time
    return local_datetime.dst() - datetime.timedelta(0)  # type: ignore


async def check_dst(utc_time_ms, timezone_str):
    """
    Check if dst time.
    """
    return (
        "DST"
        if await get_dst_difference(utc_time_ms, timezone_str) != datetime.timedelta(0)
        else "NT"
    )


async def adjust_for_dst(utc_time_ms, timezone_str, difference, adjustment):
    """
    Adjusts time if daylight saving applies
    """

    # Convert UTC time in milliseconds to a datetime object
    utc_datetime = datetime.datetime.utcfromtimestamp(utc_time_ms / 1000.0)

    # Convert to the club timezone
    local_timezone = pytz.timezone(timezone_str)
    local_datetime = pytz.utc.localize(utc_datetime).astimezone(local_timezone)

    # Adjust for daylight saving time
    if adjustment == "SUB":
        local_datetime -= difference
    elif adjustment == "ADD":
        local_datetime += difference

    # Convert back to UTC
    adjusted_utc_datetime = local_datetime.astimezone(pytz.UTC)

    return int(adjusted_utc_datetime.timestamp() * 1000)


async def generate_time_list(rule: str, timespan: int, timezone: str):
    """Generates a list of tuples with start and end time.

    Args:
        rule (str): Used to generate time with rrulestr
        timespan (int): booked for how many milliseconds
        timezone (int): time zone of club

    Returns:
        List of tuples with start and end time.
    """

    try:
        new_times = []
        adjustment = None
        first_booking = None
        difference = datetime.timedelta(0)
        for idx, dt in enumerate(rrulestr(rule)):
            start_datetime = await utils.UTC_to_milliseconds(str(dt))
            if await check_dst(start_datetime, timezone) == "DST":
                difference = await get_dst_difference(start_datetime, timezone)
            if idx == 0:
                first_booking = await check_dst(start_datetime, timezone)
            elif first_booking != await check_dst(start_datetime, timezone):
                if first_booking == "NT":
                    adjustment = "SUB"
                else:
                    adjustment = "ADD"
            if adjustment is not None:
                start_datetime = await adjust_for_dst(
                    start_datetime, timezone, difference, adjustment
                )
            end_datetime = start_datetime + timespan
            new_times.append((start_datetime, end_datetime))
        return new_times
    except Exception as e:
        utils.raise_exception(e=e)


async def overlap_check(
    club_id: str,
    court_ids: List[str],
    rule: str,
    start_datetime: int,
    stop_datetime: int,
):
    """Checks if there is an averlap while creating or updating activities.

    Args:
        club_id (str): ID of club.
        court_ids (list): List of court ids
        rule (str): rule to generate datetime
        start_datetime (int): start datetime
        stop_datetime (int): stop datetime.

    Returns:
        dictionary of overlaps for each court
    """

    # Get club timezone
    club_timezone = await database.get_club_name_photo_db(club_id)

    # if it's a one time booking there is no overlap
    if rule:
        new_times = await generate_time_list(
            rule, stop_datetime - start_datetime, club_timezone.get("timezone", "UTC")
        )
    else:
        new_times = [(start_datetime, stop_datetime)]

    try:
        # Add check for activity overlap
        overlap = {}
        for court_id in court_ids:
            all_bookings = list(
                mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                    {
                        "club_id": club_id,
                        "court_ids": {"$in": [court_id]},
                        "$or": [
                            {
                                "start_datetime": {"$lt": stop_datetime},
                                "end_datetime": {"$gt": start_datetime},
                            },
                            # {
                            #     "start_datetime": {
                            #         "$gte": start_datetime,
                            #         "$lte": stop_datetime,
                            #     }
                            # },
                            # {
                            #     "end_datetime": {
                            #         "$gte": start_datetime,
                            #         "$lte": stop_datetime,
                            #     }
                            # },
                        ],
                    },
                    {"_id": 1, "start_datetime": 1, "end_datetime": 1},
                )
            )

            # If court name is required
            # court_name = mongodb_client[DBInfo.database]["court_ids"].find(
            #     {"_id": ObjectId(court_id),"club_id": club_id}
            # )

            if not all_bookings:
                continue

            all_times = [
                (item["start_datetime"], item["end_datetime"]) for item in all_bookings
            ]

            all_times.extend(new_times)

            out = await utils.find_overlapping_intervals(all_times)

            if len(out) > 0:
                overlap[court_id] = out

        return overlap
    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_titles(activity_id: str, activity_type: str):
    """Generates a title for booking and matches.

    Args:
        activity_id (str): ID of activity.
        activity_type (str): Type of activity.

    Raises:
        Exception: If activity type is not valid.

    Returns:
        Dict[str, str]: Dictionary with title for booking and matches.
    """

    try:
        activity_dict = mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[activity_type]
        ].find_one(
            {"_id": ObjectId(activity_id)},
            {
                "_id": 1,
                "title": 1,
                "creator_type": 1,
                "created_by": 1,
                "no_of_players": 1,
                "tournament_type": 1,
            },
        )

        if activity_dict is None:
            activity_dict = {"title": "This booking has been deleted"}
            return activity_dict

        if activity_dict.get("title") is None:
            user_info = await get_basic_user_info(
                user_id=activity_dict.get("created_by"),
                user_type=activity_dict.get("creator_type"),
            )
            assert user_info is not None, "User not found"

            activity_dict["title"] = f"{activity_type} by {user_info.get('name')}"

        return activity_dict

    except Exception as e:
        utils.raise_exception(e=e)


async def create_activity(request_body: schemas.NewActivity):
    """Create an activity.

    Args:
        request_body: schemas.NewActivity
    """

    try:
        mongodb_client[DBInfo.database][CollInfo.activity_records].insert_one(
            request_body.dict()
        )
    except Exception as e:
        utils.raise_exception(e=e)


# async def create_activity_helper(
#     club_id,
#     court_ids,
#     request_body,
#     activity_id,
#     activity,
#     update: bool = False,
#     players: List[str] = [],
#     qt_info=None,
#     session=None,
# ):  # sourcery skip: default-mutable-arg
#     """A helper function to create activities.
#     *** All times should be in milliseconds.

#     Args:
#         club_id: ID of club.
#         court_ids: List of court_ids.
#         request_body: contains -> [status, rule, start_datetime, end_datetime, repeat_days, repeat_every and Cancellation(training and tournament)]
#         activity_id: ID of activity.
#         activity_type: Any from -> [Book Court, Match, Tournament, Training]
#         update: If it is for an update operation, will return the new activity_records without creating them. Default False.
#         players: List of players. Optional.
#     """

#     try:
#         if activity in ["Tournament", "Training"]:
#             auto_cancel_time = request_body["cancellation"]["auto_cancel_time"]
#             min_no_player = request_body["cancellation"]["min_no_player"]
#         else:
#             auto_cancel_time = None
#             min_no_player = None

#         if request_body["recurrent"]["status"] is False:
#             expire_at = await create_expiration_date(
#                 request_body["start_datetime"], auto_cancel_time, min_no_player
#             )
#             new_activity = {
#                 "club_id": club_id,
#                 "court_ids": court_ids,
#                 "activity_type": activity,
#                 "activity_id": activity_id,
#                 "start_datetime": request_body["start_datetime"],
#                 "end_datetime": request_body["stop_datetime"],
#                 "expire_at": expire_at,
#                 "players": players,
#             }

#             if qt_info is not None:
#                 new_activity["code"] = qt_info["access_code"]
#                 new_activity["qt_requests"] = 1
#             if update:
#                 return [new_activity]

#             activity_id = mongodb_client[DBInfo.database][
#                 CollInfo.activity_records
#             ].insert_one(new_activity)
#             return activity_id.inserted_id
#         else:
#             new_times = await generate_time_list(
#                 request_body["recurrent"]["rule"],
#                 request_body["stop_datetime"] - request_body["start_datetime"],
#             )
#             assert (
#                 new_times != []
#             ), "Could not find any valid days to book. Maybe check the dates you provided?"
#             activity_list = []
#             for item in new_times:
#                 expire_at = await create_expiration_date(
#                     item[0], auto_cancel_time, min_no_player
#                 )
#                 new_activity = {
#                     "club_id": club_id,
#                     "court_ids": court_ids,
#                     "activity_type": activity,
#                     "activity_id": activity_id,
#                     "start_datetime": item[0],
#                     "end_datetime": item[1],
#                     "expire_at": expire_at,
#                     "players": players,
#                 }
#                 if qt_info is not None:
#                     new_activity["code"] = qt_info["access_code"]
#                     new_activity["qt_requests"] = 1
#                 activity_list.append(new_activity)
#                 # await create_activity(schemas.NewActivity(**new_activity))

#             if update:
#                 return activity_list
#             if session:
#                 activity_id = mongodb_client[DBInfo.database][
#                     CollInfo.activity_records
#                 ].insert_many(activity_list, session=session)
#             else:
#                 activity_id = mongodb_client[DBInfo.database][
#                     CollInfo.activity_records
#                 ].insert_many(activity_list)
#             if qt_info is not None:
#                 for item, info in zip(activity_id.inserted_ids, activity_list):
#                     await external_endpoint.qt_post_request(
#                         qt_info,
#                         item,
#                         info["court_ids"],
#                         info["start_datetime"] / 1000,
#                         info["end_datetime"] / 1000,
#                     )

#             return activity_id.inserted_ids, activity_list

#     except Exception as e:
#         utils.raise_exception(e=e)


async def create_activity_helper(
    club_id,
    court_ids,
    request_body,
    activity_info,
    activity,
    update: bool = False,
    players: List[str] = [],
    qt_info=None,
    session=None,
    user=None,
):  # sourcery skip: default-mutable-arg
    """A helper function to create activities.
    *** All times should be in milliseconds.

    Args:
        club_id: ID of club.
        court_ids: List of court_ids.
        request_body: contains -> [status, rule, start_datetime, end_datetime, repeat_days, repeat_every and Cancellation(training and tournament)]
        activity_id: ID of activity.
        activity_type: Any from -> [Book Court, Match, Tournament, Training]
        update: If it is for an update operation, will return the new activity_records without creating them. Default False.
        players: List of players. Optional.
    """

    try:
        if activity in ["Tournament", "Training", "Match"]:
            auto_cancel_time = request_body["cancellation"]["auto_cancel_time"]
            min_no_player = request_body["cancellation"]["min_no_player"]

        else:
            auto_cancel_time = None
            min_no_player = None

        # Get club timezone
        club_timezone = await database.get_club_name_photo_db(club_id)

        new_times = await generate_time_list(
            request_body["recurrent"]["rule"],
            request_body["stop_datetime"] - request_body["start_datetime"],
            club_timezone.get("timezone", "UTC"),
        )
        assert (
            new_times != []
        ), "Could not find any valid days to book. Maybe check the dates you provided?"
        activity_list = []
        activity_info_list = []
        unique_id = uuid.uuid4()
        activity_template = activity_info
        for item in new_times:
            activity_info = copy.deepcopy(activity_template)
            activity_info["start_datetime"] = item[0]
            activity_info["stop_datetime"] = item[1]
            activity_info["recurrent_id"] = str(unique_id)

            activity_info_list.append(activity_info)
            expire_at = await create_expiration_date(
                item[0], auto_cancel_time, min_no_player
            )
            new_activity = {
                "club_id": club_id,
                "court_ids": court_ids,
                "activity_type": activity,
                "recurrent_id": str(unique_id),
                "start_datetime": item[0],
                "end_datetime": item[1],
                "code": activity_info.get("code", ""),
                "expire_at": expire_at,
                "players": players,
            }
            if qt_info is not None:
                new_activity["code"] = qt_info["access_code"]
                new_activity["qt_requests"] = 1
            activity_list.append(new_activity)
        if session:
            bookings = mongodb_client[DBInfo.database][
                COLLECTION_ACTIVITY_TYPE[activity]
            ].insert_many(activity_info_list, session=session)
        else:
            bookings = mongodb_client[DBInfo.database][
                COLLECTION_ACTIVITY_TYPE[activity]
            ].insert_many(activity_info_list)
        book_list = bookings.inserted_ids
        for item_id, item in zip(book_list, activity_list):
            item["activity_id"] = str(item_id)

            # await create_activity(schemas.NewActivity(**new_activity))

        if update:
            return activity_list

        if session:
            activity_id = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].insert_many(activity_list, session=session)
        else:
            activity_id = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].insert_many(activity_list)
        if qt_info is not None:
            for item, info in zip(activity_id.inserted_ids, activity_list):
                await external_endpoint.qt_post_request(
                    qt_info,
                    item,
                    info["court_ids"],
                    info["start_datetime"] / 1000,
                    info["end_datetime"] / 1000,
                    session=session,
                )

        activity_ids = activity_id.inserted_ids
        try:
            for activity_object_id in activity_ids:
                await internal.create_event_logs_from_activity_record_id(
                    club_id=club_id,
                    event_type="ACTIVITY_CREATE",
                    source_title=request_body.get("title"),
                    activity_record_id=str(activity_object_id),
                    source_type=request_body.get("activity"),
                    source_sub_type=request_body.get("category"),
                    logged_in_user=user,
                    update_detail=None,
                    description=request_body.get("title"),
                    impacted_users_detail=[],
                )
        except Exception as e:
            raise_non_http_exception(e=e)
        return activity_id.inserted_ids, activity_list, book_list

    except Exception as e:
        utils.raise_exception(e=e)


async def get_one_activitydb(id: str):
    """Get one activity given the document id

    Args:
        id str: Document id

    Returns:
        dictionary
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"_id": ObjectId(id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def fix_title_for_book_court(player_names: List[str], creator_type: str):
    """Fix book court title in get all activities."""
    try:
        creator_dict = {"clubs": "CLUB", "staffs": "Staff", "players": "Player"}
        title = f"By {creator_dict[creator_type]}: "
        for idx, name in enumerate(player_names):
            if idx + 1 == len(player_names):
                title += f"{name}."
                break
            title += f"{name}, "
        return title

    except Exception as e:
        utils.raise_exception(e=e)


# flake8: noqa: C901
async def get_multiple_activitiesdb(
    club_id: str, coach_ids: Optional[List[ObjectIdStr]], start: int, end: int
):
    """Get multiple activity given the time frame

    Args:
        club_id (str) : ID of club.
        coach_id (str) : Optional - ID of coach.
        start (int) : start time in milliseconds
        end (int) : end time in milliseconds

    Returns:
        List
    """

    activity_records = []
    activity_details = {}

    if coach_ids:
        # Get Activity Records of Trainings
        activity_records = await database.get_activity_records_of_club_db(
            club_id=club_id, start=start, end=end, activity_types=["Training"]
        )
        if not activity_records:
            return []

        activity_ids = [
            ObjectId(activity_record["activity_id"])
            for activity_record in activity_records
        ]

        # Get Training Activity Details with activity_id
        activity_details.update(
            await database.get_trainings_info_dict_for_activity_records(
                activity_ids, coach_ids
            )
        )

        if not activity_details:
            return []

        # remove activity records which are not in activity_details
        for act_record in activity_records[:]:
            if act_record["activity_id"] not in activity_details.keys():
                activity_records.remove(act_record)

    else:
        # Get Activity Records
        activity_records = await database.get_activity_records_of_club_db(
            club_id=club_id, start=start, end=end
        )
        if not activity_records:
            return []

        activity_ids = [
            ObjectId(activity_record["activity_id"])
            for activity_record in activity_records
        ]

        # Get All Activity Details
        activity_details.update(
            await database.get_bookings_info_dict_for_activity_records(activity_ids)
        )
        activity_details.update(
            await database.get_matches_info_dict_for_activity_records(activity_ids)
        )
        activity_details.update(
            await database.get_tournaments_info_dict_for_activity_records(activity_ids)
        )
        activity_details.update(
            await database.get_trainings_info_dict_for_activity_records(activity_ids)
        )

        if not activity_details:
            return []

        # Change Title for Book Court
        player_firebase_ids = []
        player_firebase_id_to_name = {}

        for activity_record in activity_records:
            if activity_record["activity_type"] == "Book Court":
                player_firebase_ids.extend(activity_record["players"])

        if player_firebase_ids:
            player_infos = await database.get_user_names_db(player_firebase_ids)

            for item in player_infos:
                player_firebase_id_to_name[item["player_id"]] = item["name"]

    # Get Fully Paid Status
    activity_record_ids = [
        str(activity_record["_id"]) for activity_record in activity_records
    ]

    activity_record_id_to_fully_paid = await database.get_fully_paid_info_db(
        activity_record_ids
    )

    book_court_ids = [
        (
            str(activity_record["_id"])
            if activity_record["activity_type"] == "Book Court"
            else None
        )
        for activity_record in activity_records
    ]
    # For Book Court - Kuwait - Split payments - fully paid
    book_court_activity_record_id_to_fully_paid = (
        await database.check_fully_paid_book_court_kuwait(book_court_ids)
    )

    # Get Chat seen status
    activity_record_oids = [
        activity_record["_id"] for activity_record in activity_records
    ]
    chat_info_map = {
        chat_info["channelId"]: chat_info["seen"]
        for chat_info in await database.get_chats_seen_status_db(
            activity_record_oids, club_id
        )
    }

    # Get court names
    activity_court_ids = []
    for activity_record in activity_records:
        activity_court_ids.append(activity_record["court_ids"])

    valid_court_ids = [
        ObjectId(court_id)
        for court_id in activity_court_ids
        if ObjectId.is_valid(court_id)
    ]

    court_infos = await database.get_name_of_court_ids(valid_court_ids)
    court_info_map = {
        court_info["court_id"]: court_info["name"] for court_info in court_infos
    }

    # Get isForSplit from transactions with activity_record_ids
    split_info = await database.get_is_for_split_status_from_source_id_list(
        activity_record_ids
    )

    for activity_record in activity_records:
        # Convert _id to string
        activity_record["_id"] = str(activity_record["_id"])

        # Append court names
        activity_record["court_names"] = [
            court_info_map.get(activity_record["court_ids"], "INVALID COURT_ID")
        ]
        activity_record["court_ids"] = [activity_record["court_ids"]]

        # Add chat seen status
        activity_record["chat_seen_status"] = chat_info_map.get(
            str(activity_record["_id"]), True
        )

        # Merge activity details
        activity_detail = activity_details.get(activity_record["activity_id"]) or {}
        if not activity_detail:
            activity_record["title"] = "This booking has been deleted"
            continue

        activity_record.update(activity_detail)

        # Add fully paid status
        activity_record["fully_paid"] = activity_record_id_to_fully_paid.get(
            str(activity_record["_id"]), False
        )
        if (
            book_court_ids != []
            and activity_record["_id"] in book_court_activity_record_id_to_fully_paid
        ):
            if (
                book_court_activity_record_id_to_fully_paid[activity_record["_id"]][
                    "courtType"
                ]
                == "single"
                and len(activity_record.get("players", [])) == 2
            ) or (
                book_court_activity_record_id_to_fully_paid[activity_record["_id"]][
                    "courtType"
                ]
                == "double"
                and len(activity_record.get("players", [])) == 4
            ):
                activity_record["fully_paid"] = activity_record_id_to_fully_paid.get(
                    str(activity_record["_id"]), False
                )
            else:
                activity_record[
                    "fully_paid"
                ] = book_court_activity_record_id_to_fully_paid[activity_record["_id"]][
                    "playerCount"
                ]

        # Add split information - True/False/None
        activity_record["split"] = split_info.get(activity_record["_id"], None)

        # Add no_of_players
        activity_record["no_of_players"] = activity_record.get("no_of_players", 4)

        # Add current_no_of_players
        activity_record["current_no_of_players"] = len(
            activity_record.get("players", [])
        )

        # Change Activity Title
        if activity_record["activity_type"] == "Book Court":
            activity_record["title"] = await fix_title_for_book_court(
                player_names=[
                    player_firebase_id_to_name.get(player_id, "UNKNOWN")
                    for player_id in activity_record["players"]
                ],
                creator_type=activity_record.get("creator_type"),
            )
        elif activity_record["activity_type"] == "Match":
            activity_record["title"] = "Open Match"

        if activity_record["activity_type"] == "Book Court":
            # Set activity is a player booking or not. player_booking: true | false
            # Check the category is player_boking
            activity_record["player_booking"] = (
                activity_details[activity_record["activity_id"]]["category"]
                == "player_booking"
            )
            # activity_record["not_available"] = (
            #     activity_record["category"] == "not available"
            # )
            # activity_record["subscription"] = activity_record["category"] == "subscription"
            # activity_record["competition"] = activity_record["category"] == "competition"
            # activity_record["other_activity"] = (
            #     activity_record["category"] == "other activity"
            # )
            # activity_record["facility"] = activity_record["category"] == "facility"
            # activity_record["series_game_ordinary"] = (
            #     activity_record["category"] == "series game ordinary"
            # )
            # activity_record["series_game_extra"] = (
            #     activity_record["category"] == "series game extra"
            # )

    return activity_records


async def remove_one_activitydb(id: str, jwt: str, user=None):
    """Delete one activity given the document id

    Args:
        id (str): activity_records_id of the activity to be deleted
        jwt (str): JWT of the user
    """
    # check if activity record exists
    # don't allow to delete past or ongoing bookings
    # remove activity record from db

    # refund paid players
    # update transactions if players paid with credit

    # remove chat channel
    # remove chat channel members

    # remove qt booking if exists

    activity_record_doc = await database.get_activity_record_info_db(id)

    try:
        assert activity_record_doc, "Activity does not exist."

        current_timestamp = await utils.current_utc_timestamp_in_milliseconds()

        assert current_timestamp < activity_record_doc.get(
            "start_datetime"
        ) and current_timestamp < activity_record_doc.get(
            "end_datetime"
        ), "You CANNOT delete ongoing or past bookings."

        activity_type = activity_record_doc.get("activity_type")
        # player_count = len(activity_record_doc.get("players", []))

    except Exception as e:
        utils.raise_exception(e=e)

    activity_doc = await database.get_activity_info_db(
        activity_record_doc.get("activity_id"), activity_type
    )

    category = activity_doc.get("category")
    await check_series_matches_booking(id, category)
    transaction_docs = await database.get_transaction_docs_by_source_id_db(id)

    try:
        assert activity_doc, "Activity does not exist."

        # max_player_count = (
        #     4
        #     if activity_record_doc.get("activity_type") in ["Book Court", "Match"]
        #     else activity_doc.get("no_of_players")
        # )
        # assert (
        #     player_count < max_player_count
        # ), "You CANNOT delete fully-booked activities."

        # Refund players
        if len(transaction_docs) > 0:
            refunds_user_ids = [
                transaction_doc.get("userId") for transaction_doc in transaction_docs
            ]
            reason = "Activity deleted by club"
            try:
                await external_endpoint.refunds.club_refund_activity_with_auth(
                    jwt,
                    id,
                    ACTIVITY_RECORD_ACTIVITY_TYPE[activity_type],
                    refunds_user_ids,
                    reason,
                )
            except Exception as e:
                logger.info(f"remove_one_activitydb Refund failed for: {e}")

        # delete qt_bookings if exists
        if activity_record_doc.get("qt_requests") is not None:
            qt_info = await external_endpoint.qt_system_check(
                activity_record_doc["club_id"]
            )

            await external_endpoint.qt_delete_request(
                qt_info,
                str(activity_record_doc["_id"]),
                activity_record_doc["court_ids"],
                activity_record_doc["activity_id"],
                activity_record_doc["activity_type"],
            )
            # TODO Add notification for delete and failure

        # Delete activity record
        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_one(
            {"_id": ObjectId(id)}
        )

        # delete the chat channel linked to the activity_record_id
        deleted_chatchannels = mongodb_client[DBInfo.database][
            CollInfo.chatchannels
        ].delete_one({"_id": ObjectId(id)})
        logger.info(f"deleted_chatchannels: {deleted_chatchannels.raw_result}")

        # delete the chat memebers linked to the chat channel
        deleted_chatChannelMembers = mongodb_client[DBInfo.database][
            CollInfo.chatChannelMembers
        ].delete_many({"channelId": id})
        logger.info(
            f"deleted_chatChannelMembers: {deleted_chatChannelMembers.raw_result}"
        )

        # Sending mail for booking cancellation to the players
        is_team = (
            activity_doc.get("tournament_type", "").startswith("Team")
            if activity_doc.get("activity", "") == "Tournament"
            else False
        )
        player_id_list = []
        if is_team:
            for player in activity_record_doc.get("players"):
                player_id_list.extend(player)
        else:
            player_id_list = activity_record_doc.get("players", [])
        user_docs = list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_id_list}},
                {"email": 1, "name": 1},
            )
        )
        club_info = await database.get_club_full_info_from_db(
            id=activity_record_doc["club_id"]
        )
        start_date = datetime.datetime.fromtimestamp(
            activity_record_doc.get("start_datetime") / 1000,
            pytz.timezone(club_info.get("timezone")),
        ).strftime("%Y-%m-%d")
        for user_doc in user_docs:
            cancelation_mail = await internal.generate_cancelation_mail(
                player_email=user_doc.get("email"),
                username=user_doc.get("name"),
                activity_name=activity_doc.get("title"),
                start_date=start_date,
                club_name=club_info.get("name"),
                refund_type=club_info.get("refund_type"),
            )
            await internal.send_mail(cancelation_mail)

        # Created event logs
        await internal.create_event_logs_from_activity_record_id(
            club_id=activity_record_doc.get("club_id"),
            event_type="ACTIVITY_REMOVE",
            source_title=activity_doc.get("title") if activity_doc else "",
            activity_record_id=str(activity_record_doc.get("_id")),
            source_type=activity_record_doc.get("activity_type"),
            source_sub_type=activity_doc.get("category") if activity_doc else "",
            logged_in_user=user,
            update_detail=None,
            description=activity_doc.get("title") if activity_doc else "",
            impacted_users_detail=[],
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_recurring_activitydb(id: str, user=None):
    """Delete Recurring Activity for the given id.

    Args:
        id (str) : ID of activity.

    Returns:
        bool
    """

    activity_record_doc = await database.get_activity_record_info_db(id)

    try:
        assert activity_record_doc, "Activity does not exist."

        # don't allow to delete past or ongoing bookings
        current_time_in_ms = await utils.current_utc_timestamp_in_milliseconds()
        assert (
            activity_record_doc["start_datetime"] > current_time_in_ms
        ), "You CANNOT delete ongoing or past bookings."

    except Exception as e:
        utils.raise_exception(e=e)

    activity_doc = await database.get_activity_info_db(
        activity_record_doc.get("activity_id"), activity_record_doc.get("activity_type")
    )

    if activity_record_doc.get("activity_type") == "Book Court":
        if activity_doc and activity_doc.get("category"):
            await check_series_matches_booking(id, activity_doc.get("category"))

    try:
        filter_query = {
            "$and": [
                {
                    "$or": [
                        {"activity_id": activity_record_doc["activity_id"]},
                        {"recurrent_id": activity_record_doc.get("recurrent_id", "")},
                    ]
                },
                {
                    "start_datetime": {
                        "$gte": int(activity_record_doc["start_datetime"])
                    }
                },
                {
                    "start_datetime": {
                        "$gte": await utils.current_utc_timestamp_in_milliseconds()
                    }
                },
            ],
            "players": {"$size": 0},
        }
        deleted_activities = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                filter_query, projection=["_id", "court_ids", "activity_id"]
            )
        )
        assert deleted_activities, "No activity with 0 players found to delete."

        # Retrieve the IDs of matching activities
        deleted_activity_ids = [doc["_id"] for doc in deleted_activities]
        deleted_id_strs = [str(item) for item in deleted_activity_ids]
        # QT delete
        # delete qt_bookings if exists
        # enable_qt = True
        if activity_record_doc.get("qt_requests") is not None:
            qt_info = await external_endpoint.qt_system_check(
                activity_record_doc["club_id"]
            )

            for booking_id in deleted_activities:
                await external_endpoint.qt_delete_request(
                    qt_info,
                    str(booking_id["_id"]),
                    booking_id["court_ids"],
                    booking_id["activity_id"],
                    activity_record_doc["activity_type"],
                )
        # else:
        #     enable_qt = False

        # Delete matching records
        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_many(
            filter_query
        )

        mongodb_client[DBInfo.database][CollInfo.chatchannels].delete_many(
            {"_id": {"$in": deleted_activity_ids}}
        )

        mongodb_client[DBInfo.database][CollInfo.chatChannelMembers].delete_many(
            {"channelId": {"$in": deleted_id_strs}}
        )
        try:
            for activity_id in deleted_id_strs:
                # Created event logs
                await internal.create_event_logs_from_activity_record_id(
                    club_id=activity_record_doc.get("club_id"),
                    event_type="ACTIVITY_REMOVE",
                    source_title=activity_doc.get("title") if activity_doc else "",
                    activity_record_id=activity_id,
                    source_type=activity_record_doc.get("activity_type"),
                    source_sub_type=(
                        activity_doc.get("category") if activity_doc else ""
                    ),
                    logged_in_user=user,
                    update_detail=None,
                    description=activity_doc.get("title") if activity_doc else "",
                    impacted_users_detail=[],
                )
        except Exception as e:
            raise_non_http_exception(e=e)

    except Exception as e:
        utils.raise_exception(e=e)


async def check_cancelation_time(activity):
    """Checks if there is still time to cancel a booking.

    Args:
        acivity (schemas.Activity)

    Returns:
        bool
    """

    try:
        doc = mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[activity["activity_type"]]
        ].find_one({"_id": ObjectId(activity["activity_id"])})

        assert doc is not None, "Activity does not exist."

        return (
            doc["start_datetime"] - await utils.current_utc_timestamp_in_milliseconds()
            >= doc["cancellation"]["cancellation_period"]
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_player_db(
    request: Request,
    activity_record_id: str,
    player_id: str,
    refund: bool,
    club_id: str,
    user,
):
    """Remove a player from an activity.
        - get activity record with aggregation
        - check if player is in activity

    Args:
        activity_records_id: str
        player_id: str
        refund: bool
    """

    activity_record = await database.get_activity_record_to_remove_player(
        activity_record_id=activity_record_id
    )

    try:
        assert activity_record is not None, "Activity record not found."

        # Activity cancellation update
        activity_info = mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[activity_record["activity_type"]]
        ].find_one(
            {"_id": ObjectId(activity_record.get("activity_id"))},
            {"cancellation": 1, "title": 1},
        )
        assert activity_info is not None, "Activity not found."

        cancellation = activity_info.get("cancellation", None)
        expire_at = None
        if cancellation:
            expire_at = await create_expiration_date(
                activity_record.get("start_datetime"),
                cancellation.get("auto_cancel_time"),
                cancellation.get("min_no_player"),
            )

        team = activity_record.get("players_type") == "array"

        player_ids = []
        if team:
            # if player_id is a list of player ids
            for player_ids_list in activity_record.get("players", [[]]):
                if player_id in player_ids_list:
                    player_ids = player_ids_list
                    break

            activity_record_removed_player = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].update_one(
                {"_id": ObjectId(activity_record_id)},
                {
                    "$pull": {"players": {"$elemMatch": {"$in": [player_id]}}},
                    "$set": {"expire_at": expire_at},
                },
            )
        else:
            player_ids = [player_id]
            activity_record_removed_player = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].update_one(
                {"_id": ObjectId(activity_record_id)},
                {
                    "$pull": {"players": {"$in": player_ids}},
                    "$set": {"expire_at": expire_at},
                },
            )

        assert (
            activity_record_removed_player.modified_count > 0
        ), "Player not found in activity."

        # Remove player from chat channel
        chatchannels = mongodb_client[DBInfo.database][
            CollInfo.chatchannels
        ].update_one(
            {"_id": ObjectId(activity_record_id)},
            {"$pull": {"participants": {"userId": {"$in": player_ids}}}},
        )

        if chatchannels.modified_count < 1:
            logger.info(
                f"Player {player_ids} not found in chat channel: {activity_record_id}"
            )

        # remove chat channel member
        chat_channel_member = mongodb_client[DBInfo.database][
            CollInfo.chatChannelMembers
        ].delete_many({"channelId": activity_record_id, "userId": {"$in": player_ids}})

        if chat_channel_member.deleted_count < 1:
            logger.info(
                f"Player {player_ids} not found in chat channel: {activity_record_id}"
            )

        # Update Activity Joins if exists
        player_activity_join_doc = (
            await database.update_activity_joins_for_removed_players(
                activity_record_id=activity_record_id,
                player_ids=player_ids,
                user_id=user[0],
            )
        )

        # update fully_paid in activity records
        # await database.update_fully_paid_db(
        #     activity_record_id, await fully_paid_check(activity_record_id)
        # )

        # TODO: If all players in a Match are lock slots except for game Lead remove everyone
        # TODO: Otherwise he next actual player becomes the game lead.

        # Update Activity Joins for Match for other players and assing new game_lead
        if (
            activity_record["activity_type"] == "Match"
            and player_activity_join_doc
            and player_activity_join_doc.get("position")
            and player_activity_join_doc.get("position", 4) < 4
        ):
            # update activity joins doc of other players to fill in the position
            mongodb_client[DBInfo.database][CollInfo.activity_joins].bulk_write(
                [
                    UpdateMany(
                        {
                            "activity_record_id": activity_record_id,
                            "position": {"$gt": player_activity_join_doc["position"]},
                        },
                        {"$inc": {"position": -1}},
                    ),
                    UpdateOne(
                        {
                            "activity_record_id": activity_record_id,
                            "position": 1,
                        },
                        {"$set": {"game_lead": True}},
                    ),
                ]
            )

        # Remove from guest user if applies
        temp_guest_names = [
            item.split("__")[-1] if item.startswith("__lock_slot__") else None
            for tm in (
                activity_record["players"] if team else [activity_record["players"]]
            )
            for item in tm
        ]
        temp_guest_names_dict = Counter(temp_guest_names)  # noqa: C901
        for item in player_ids:
            if item.startswith("__lock_slot__"):
                guest_name = item.split("__")[-1]
                if temp_guest_names_dict[guest_name] == 1:
                    guest_remove = await database.remove_guest_user_activity(
                        activity_record["club_id"], guest_name, activity_record_id
                    )
                    assert (
                        guest_remove.modified_count > 0
                    ), f"Activity was not removed from guest users for {guest_name}. Club id: {activity_record['club_id']}"

        # Update tournament matchmaking
        if activity_record["activity_type"] == "Tournament":
            await internal.tournament_matchmaking_helper(activity_record_id, True)

        # Get club name
        club_info = await database.get_club_full_info_from_db(
            id=activity_record["club_id"]
        )
        club_name = club_info["name"] if club_info else "The Club"

        # Get waiting players to notify them of free spot
        waiting_players_joins = await database.get_waiting_list_players(
            activity_record_id=activity_record_id
        )
        waiting_players_ids = []
        for waiting_players in waiting_players_joins:
            waiting_players_ids.extend(waiting_players["player_ids"])

        all_player_ids = player_ids + waiting_players_ids

        # Get player_infos as list
        all_player_docs = await database.get_players_info_for_notification(
            player_ids=all_player_ids
        )

        user_docs = [
            player_doc
            for player_doc in all_player_docs
            if player_doc["firebaseUID"] in player_ids
        ]

        # Notification message for remove player
        translate_remove_player = {
            "club_name": club_name,
            "activity_type": activity_record["activity_type"],
            "translation_type": "REMOVE_PLAYER_FROM_ACTIVITY",
        }
        translate_refund_player = {
            "club_name": club_name,
            "activity_type": activity_record["activity_type"],
            "translation_type": "PLAYER_REFUNDED_SUCCESSFULLY",
        }

        player_mongo_ids = [user_id_doc["userId"] for user_id_doc in user_docs]

        # Get the transaction details
        transaction_doc = mongodb_client[DBInfo.database][
            CollInfo.transactions
        ].find_one(
            {
                "sourceId": activity_record_id,
                "userId": {"$in": player_mongo_ids},
                "status": {
                    "$in": [
                        "PAYMENT_SUCCESS",
                        "PAYMENT_HOLD",
                    ]
                },
            }
        )

        # remove activity record bool
        remove_activity_record = False
        # If not first: remove player, refund regardless of club's refund field.
        # If first: set status to JOB_FAILED, refund all who paid, delete activity_record.
        players_to_refund = []
        if activity_record["activity_type"] == "Book Court":
            first_player = activity_record["players"][0]
            player_mongo_id = await database.get_player_mongo_id(player_id)
            first_player_mongo_id = await database.get_player_mongo_id(first_player)
            # Get Activity Details
            activity_booking = await database.get_activity_info_db(
                activity_id=activity_record.get("activity_id", ""),
                activity_type=activity_record["activity_type"],
            )
            assert activity_booking, "Could not find activity details."
            category = activity_booking.get("category")
            if category == "player booking":

                # Get transaction doc of the first player
                transaction_doc = await database.get_transaction_info_by_source_id(
                    source_id=activity_record_id,
                    user_mongo_id=str(first_player_mongo_id["mongodb_id"]),
                )
                transaction_id = str(transaction_doc.get("_id"))

                if transaction_doc:
                    # Check the current state of the document before update
                    split_payment = mongodb_client[DBInfo.database][
                        CollInfo.split_payment_trackers
                    ].find_one({"transactionId": transaction_id})
                if player_id == first_player:  # If it is the first player
                    # Delete the activity record
                    remove_activity_record = True
                    if split_payment:
                        # Updating jobs of split payment trackers status to failed
                        mongodb_client[DBInfo.database][CollInfo.jobs].update_one(
                            {"JobName": str(split_payment["_id"])},
                            {"$set": {"status": "JOB_FAILED"}},
                        )

                        # Refunding players who payed
                        for player in split_payment["players"]:
                            if player["hasPaid"]:
                                players_to_refund.append(player["id"])

                else:  # If it's NOT the first player

                    split_payment = mongodb_client[DBInfo.database][
                        CollInfo.split_payment_trackers
                    ].find_one_and_update(
                        {"transactionId": transaction_id},
                        {
                            "$pull": {
                                "players": {"id": str(player_mongo_id["mongodb_id"])}
                            }
                        },
                    )
                    for item in split_payment["players"]:
                        if (
                            item["id"] == str(player_mongo_id["mongodb_id"])
                            and item["hasPaid"]
                        ):
                            # Player should be refunded
                            players_to_refund.append(player_id)

        if refund and user_docs:
            if (
                transaction_doc
                and transaction_doc["status"] in ["PAYMENT_SUCCESS", "PAYMENT_HOLD"]
                and transaction_doc.get("amount", 0) > 0
            ):
                # Refund players
                refund_response = (
                    await external_endpoint.club_refund_activity_with_auth(
                        jwt=str(request.headers.get("Authorization")),
                        activity_record_id=activity_record_id,
                        activity_type=ACTIVITY_RECORD_ACTIVITY_TYPE[
                            activity_record["activity_type"]
                        ],
                        player_ids=[transaction_doc.get("userId")],
                        reason="Player removed by club from activity.",
                    )
                )
                logger.info("Refund for player being removed: ", refund_response)
        elif players_to_refund != []:
            # Refund players
            mongo_ids_dict = await database.get_players_mongo_ids(players_to_refund)
            mongo_ids = [item["_id"] for item in mongo_ids_dict]

            refund_response = await external_endpoint.club_refund_activity_with_auth(
                jwt=str(request.headers.get("Authorization")),
                activity_record_id=activity_record_id,
                activity_type=ACTIVITY_RECORD_ACTIVITY_TYPE[
                    activity_record["activity_type"]
                ],
                player_ids=mongo_ids,
                reason="Player removed by club from activity.",
            )
            logger.info("Refund for player being removed: ", refund_response)

        # NOTIFICATION SECTION
        # Notification settings
        player_infos = await internal.notification_filter(
            activity_record["club_id"],
            club_info["timezone"],
            all_player_docs,
            "",
        )
        if player_infos == []:
            return player_ids, remove_activity_record

        # Send notification to all players
        if all_player_docs:
            # Get Activity Details
            activity_booking = {}
            activity_type = activity_record["activity_type"]
            if activity_type == "Tournament":
                activity_booking = await database.get_tournament_details_for_notif_db(
                    activity_id=activity_record.get("activity_id", "")
                )

            translate_spot = {
                "activity_type": activity_record["activity_type"],
                "translation_type": "SPOT_AVAILABLE",
            }
            for player_info in all_player_docs:
                translate_remove_player["lang"] = player_info.get("lang", "en")
                translate_remove_player = schemas.TranslationDict(
                    **translate_remove_player
                ).dict()
                notification_body = utils.translator.translate(translate_remove_player)

                if refund and transaction_doc and transaction_doc.get("amount", 0) > 0:
                    translate_refund_player["lang"] = player_info.get("lang", "en")
                    translate_refund_player = schemas.TranslationDict(
                        **translate_refund_player
                    ).dict()
                    notification_body += " " + utils.translator.translate(
                        translate_refund_player
                    )

                translate_spot["numbers"] = ["1"]
                translate_spot["lang"] = player_info.get("lang", "en")
                translate_spot = schemas.TranslationDict(**translate_spot).dict()

                player_info["title"] = club_name
                player_info["body"] = (
                    notification_body
                    if player_info in user_docs
                    else utils.translator.translate(translate_spot)
                )
                player_info["imageUrl"] = club_info["photo_url"]

                player_info["payload"] = {
                    "id": activity_record_id,
                    "type": NOTIFICATION_PAYLOAD_ACTIVITY_TYPE.get(
                        activity_record.get("activity_type")
                    ),
                    "email": club_info["email"],
                    "profileType": "club",
                    "club_id": activity_record["club_id"],
                }

                if activity_booking.get("activity", "") == "Tournament":
                    match_type = activity_booking.get("tournament_type", "")
                    player_info["payload"][
                        "matchType"
                    ] = NOTIFICATION_PAYLOAD_MATCH_TYPE.get(match_type)

                elif activity_booking.get("activity", "") == "Training":
                    player_info["payload"]["matchType"] = "training"

            await database.create_send_same_notifications_to_players(
                notifications_list=all_player_docs
            )

        # Sending mail for booking cancellation to the players
        user_doc = mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id},
            {"email": 1, "name": 1},
        )

        if user_doc is not None:
            player_email = user_doc.get("email", "")
            username = user_doc.get("name")
            activity_name = activity_info.get("title")
            start_date = datetime.datetime.fromtimestamp(
                activity_record.get("start_datetime") / 1000,
                pytz.timezone(club_info.get("timezone")),
            ).strftime("%Y-%m-%d")
            cancelation_mail = await internal.generate_cancelation_mail(
                player_email=player_email,
                username=username,
                activity_name=activity_name,
                start_date=start_date,
                club_name=club_info.get("name"),
                refund_type=club_info.get("refund_type"),
            )
            await internal.send_mail(cancelation_mail)

            # external_endpoint.club_auto_refund_activity_without_auth(
            #     club_id,
            #     activity_record_id,
            #     matched_activity_type,
            #     players_to_refund,
            #     "removing players",
            # )

        return player_ids, remove_activity_record
    except Exception as e:
        utils.raise_exception(e=e)


async def update_series_match_records_start_and_end_datetime(
    activity_id, activity_records_id, start_datetime, stop_datetime, court_ids
):
    try:
        club_booking = mongodb_client[DBInfo.database][CollInfo.bookings].find_one(
            {"_id": ObjectId(activity_id)}
        )
        assert (
            club_booking is not None
        ), f"No club booking associated with activity record {activity_records_id}"

        category = club_booking.get("category")
        update_field = {}
        if start_datetime:
            update_field["startDatetime"] = start_datetime
        if stop_datetime:
            update_field["endDatetime"] = stop_datetime
        if court_ids:
            update_field["courtId"] = court_ids[0]
            court_info = await internal.get_court_info(court_ids[0])
            court_name = court_info.get("name")
            update_field["courtName"] = court_name
        if category == "series game ordinary" or category == "series game extra":
            mongodb_client[DBInfo.database][CollInfo.match].update_many(
                {"bookingId": activity_records_id},
                {"$set": update_field},
            )
    except Exception as e:
        utils.raise_exception(e=e)


async def update_activity_record_db(
    club_id: str,
    from_court_id: str,
    activity_records_id: str,
    request_body: schemas.UpdateActivityRecord,
):
    """Update an activity.

    Args:
        activity_records_id: str
        from_court_id: str
        request_body: schemas.UpdateActivityRecord
    """

    try:
        request_body_dict = request_body.dict(exclude_none=True)

        # Convert court_ids from list to string
        request_body_dict["court_ids"] = request_body_dict.get("court_ids", [None])[0]

        # Fetch activity
        activity = mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"_id": ObjectId(activity_records_id)},
            {
                "activity_type": 1,
                "activity_id": 1,
                "start_datetime": 1,
                "end_datetime": 1,
                "court_ids": 1,
                "expire_at": 1,
                "players": 1,
                "code": 1,
                "qt_requests": 1,
            },
        )
        assert activity is not None, "Could not find activity"

        assert (
            from_court_id in activity["court_ids"]
        ), f"{from_court_id}: from_court_id provided has not been booked by this activity."

        # If from_court_id == court_ids -> same court
        if request_body_dict["court_ids"] == from_court_id:
            request_body_dict["court_ids"] = None

        if request_body_dict.get("court_ids") is None:
            court_ids = activity["court_ids"]

        elif request_body_dict.get("court_ids") in activity["court_ids"]:
            return {
                request_body_dict.get("court_ids"): (
                    activity["start_datetime"],
                    activity["end_datetime"],
                )
            }
        else:
            court_ids = [
                request_body_dict.get("court_ids") if item == from_court_id else item
                for item in activity["court_ids"]
            ]

        if "start_datetime" in request_body_dict.keys():
            start_datetime = request_body_dict["start_datetime"]
            stop_datetime = request_body_dict["end_datetime"]
        else:
            start_datetime = activity["start_datetime"]
            stop_datetime = activity["end_datetime"]

        overlap = await overlap_check(
            club_id, court_ids, "", start_datetime, stop_datetime
        )

        # Find old activity time
        time_list = [
            (
                activity["court_ids"],
                Interval(activity["start_datetime"], activity["end_datetime"]),
            )
        ]

        overlap = await internal.remove_current_activity_overlap(time_list, overlap)
        if len(overlap.keys()) > 0:
            return {
                "overlap": True,
                "created": False,
                "info": "Overlaps with other activities.",
            }

        # get player mongo id and check for transaction doc with userID, sourceID ad isForSplit: true
        # update transaction and jobs collection if it's a split booking
        if len(activity["players"]) > 0:
            player_one_mongo_id = await database.get_player_mongo_id(
                activity["players"][0]
            )

            transaction_doc = mongodb_client[DBInfo.database][
                CollInfo.transactions
            ].find_one(
                {
                    "sourceId": activity_records_id,
                    "userId": player_one_mongo_id["mongodb_id"],
                    "isForSplit": True,
                },
                {
                    "createdAt": 1,
                    "_id": 1,
                },
            )
            if transaction_doc:
                capture_expire_time = utils.ms_to_UTC(
                    stop_datetime
                ) + datetime.timedelta(hours=2)
                transaction_doc["createdAt"] = transaction_doc["createdAt"].replace(
                    tzinfo=datetime.timezone.utc
                )

                first_capture_expire_time = min(
                    capture_expire_time - datetime.timedelta(minutes=5),
                    transaction_doc["createdAt"] + datetime.timedelta(days=6),
                )

                mongodb_client[DBInfo.database][CollInfo.transactions].update_one(
                    {
                        "sourceId": activity_records_id,
                        "userId": player_one_mongo_id["mongodb_id"],
                        "isForSplit": True,
                    },
                    {
                        "$set": {
                            "captureExpirationTime": capture_expire_time,
                            "firstCaptureExpirationTime": first_capture_expire_time,
                        }
                    },
                )
                jobs_update = mongodb_client[DBInfo.database][CollInfo.jobs].update_one(
                    {"jobMeta.transactionId": str(transaction_doc["_id"])},
                    {
                        "$set": {
                            "startTime": capture_expire_time,
                            "firstCapture": first_capture_expire_time,
                            "jobMeta.captureExpirationTime": capture_expire_time,
                        }
                    },
                )
                if jobs_update:
                    logger.info(
                        f"Transaction and jobs were updated. New capture expired time: {capture_expire_time}"
                    )

        if activity["activity_type"] == "Training":
            training_coach = mongodb_client[DBInfo.database][
                COLLECTION_ACTIVITY_TYPE[activity["activity_type"]]
            ].find_one(
                {"_id": ObjectId(activity["activity_id"])},
                {"_id": 0, "coach_id": 1},
            )
            assert training_coach is not None, "Training not found."
            coach_time_list = [
                (
                    start_datetime,
                    stop_datetime,
                )
            ]
            pipeline_match = {
                "coach_id": training_coach["coach_id"],
                "_id": {"$nin": [ObjectId(activity["activity_id"])]},
            }
            coach_overlaps = await internal.overlap_in_coach_db(
                activity["activity_type"], pipeline_match, coach_time_list
            )
            if coach_overlaps:
                coach_info = await internal.get_a_coach_from_db(
                    training_coach["coach_id"]
                )
                return {
                    "overlap": True,
                    "created": False,
                    "info": f"Can't create {activity['activity_type']}. {coach_info.get('name', 'Coach')} is not available for the selected date & time",
                }
        # Add a check for : If booking needs to be updated
        booking = mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[activity["activity_type"]]
        ].find_one(
            {"_id": ObjectId(activity["activity_id"])},
            {"recurrent": 1, "cancellation": 1, "recurrent_id": 1},
        )

        assert booking is not None, "Could not find booking"

        if (
            booking["recurrent"]["status"] is False
            or booking.get("recurrent_id", "") != ""
        ):
            mongodb_client[DBInfo.database][
                COLLECTION_ACTIVITY_TYPE[activity["activity_type"]]
            ].update_one(
                {"_id": ObjectId(activity["activity_id"])},
                {
                    "$set": {
                        "court_ids": court_ids,
                        "start_datetime": start_datetime,
                        "stop_datetime": stop_datetime,
                    }
                },
            )

        # Update expire_at if needed
        expire_at = activity["expire_at"] if "expire_at" in activity.keys() else None
        if expire_at is not None:
            # if a full match is updated the payment limit is start time
            if activity["activity_type"] == "Match" and len(activity["players"]) >= 4:
                expire_at = utils.ms_to_UTC(start_datetime)
            if "cancellation" in booking.keys() and booking["cancellation"] is not None:
                min_no_player = booking["cancellation"]["min_no_player"]
            else:
                min_no_player = 0
            if (
                "players" in activity.keys()
                and len(activity["players"]) < min_no_player
            ):
                expire_at = await create_expiration_date(
                    start_datetime,
                    booking["cancellation"]["auto_cancel_time"],
                    booking["cancellation"]["min_no_player"],
                )
            elif "players" not in activity.keys():
                expire_at = await create_expiration_date(
                    start_datetime,
                    booking["cancellation"]["auto_cancel_time"],
                    booking["cancellation"]["min_no_player"],
                )

        mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
            {"_id": ObjectId(activity_records_id)},
            {
                "$set": {
                    "court_ids": court_ids,
                    "start_datetime": start_datetime,
                    "end_datetime": stop_datetime,
                    "expire_at": expire_at,
                }
            },
        )
    except Exception as e:
        utils.raise_exception(e=e)

    if activity["activity_type"] == "Book Court":  # type: ignore
        # Update series_match records start_datetime and end_datetime
        await update_series_match_records_start_and_end_datetime(
            activity_id=activity["activity_id"],  # type: ignore
            activity_records_id=activity_records_id,
            start_datetime=start_datetime,
            stop_datetime=stop_datetime,
            court_ids=court_ids,
        )
    # delete old booking and create new qt_booking
    if activity.get("qt_requests") is not None:  # type: ignore
        qt_info = await external_endpoint.qt_system_check(club_id)
        await external_endpoint.qt_delete_request(
            qt_info,
            activity_records_id,
            activity["court_ids"],  # type: ignore
            activity["activity_id"],  # type: ignore
            activity["activity_type"],  # type: ignore
            update=True,
        )
        qt_info["access_code"] = activity["code"]  # type: ignore
        await external_endpoint.qt_post_request(
            qt_info,
            activity_records_id,
            court_ids,
            start_datetime / 1000,
            stop_datetime / 1000,
        )

    return overlap


# ----------------------- #
#      Expiration         #
# ----------------------- #
async def create_expiration_date(
    start_datetime: int, auto_cancel_time: Optional[int], min_no_player: Optional[int]
):
    """Returns a datetime object that indicates an expiration date.

    Args:
        start_datetime: int
        auto_cancel_time: int or None

    Returns:
        datetime object or None
    """

    if auto_cancel_time is None or min_no_player == 0:
        return None

    auto_cancel = await utils.milliseconds_to_UTC(start_datetime - auto_cancel_time)
    auto_cancel = "T".join(auto_cancel.split(" "))

    return datetime.datetime.strptime(auto_cancel, "%Y-%m-%dT%H:%M:%S")


async def get_activity_records_from_court_id_db(court_id: str):
    """
    Retrieve activity records associated with a given court ID from the database.

    Args:
        court_id (str): The ID of the court for which activity records are to be retrieved.

    Returns:
        list: A list of activity records associated with the specified court ID.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "court_ids": {"$elemMatch": {"$eq": court_id}},
                }
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def share_activity_db(activity_record_id: str):
    """Get information to share activity.

    Args:
        activity_records_id: str

    Returns:
        dict
    """

    activity_record_doc = await database.get_activity_record_info_db(
        activity_record_id=activity_record_id
    )

    try:
        assert activity_record_doc is not None, "Activity record not found."

    except Exception as e:
        utils.raise_exception(e=e)

    activity_doc = await database.get_activity_info_db(
        activity_record_doc.get("activity_id"), activity_record_doc.get("activity_type")
    )
    club_doc = await database.get_club_address_db(
        club_id=activity_record_doc.get("club_id")
    )

    try:
        assert activity_doc is not None, "Activity does not exist."
        assert club_doc is not None, "Club does not exist."

        sport_type = activity_doc.get("sport_type", "")
        court_ids_list = activity_record_doc.get("court_ids")
        club_info = await internal.get_club_info_detail_response(
            activity_record_doc.get("club_id")
        )

        court_id = [ObjectId(court_id) for court_id in court_ids_list]
        court_sport_types = await database.get_court_sport_types_db(court_ids=court_id)
        # Check if court_sport_types is not empty

        if not court_sport_types:
            utils.raise_exception(
                message="No court sport types found for the given court ids",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        # Determine the sport type
        sport_types = [
            ct.get("sport_type") for ct in court_sport_types if ct.get("sport_type")
        ]

        if not sport_types:
            utils.raise_exception(
                message="No valid sport type found",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        sport_type = sport_types[0].upper()
        if sport_type and club_info:
            matching_system = next(
                (
                    item["system"]
                    for item in club_info.get("levelSystem", [])
                    if item["sportType"] == sport_type
                ),
                None,
            )

            if matching_system:
                # Convert activity levels using the matching system
                updated_min_level = await database.convert_player_level(
                    level=activity_doc.get("min_level"),
                    sport_type=sport_type,
                    current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                    target_system=matching_system,
                )

                updated_max_level = await database.convert_player_level(
                    level=activity_doc.get("max_level"),
                    sport_type=sport_type,
                    current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                    target_system=matching_system,
                )

                # Update activity_doc with converted levels
                activity_doc["min_level"] = updated_min_level
                activity_doc["max_level"] = updated_max_level

        return {
            "title": activity_doc.get("title"),
            "activity_record_id": activity_record_id,
            "activity_id": activity_record_doc.get("activity_id"),
            "activity_type": activity_record_doc.get("activity_type", ""),
            "start_datetime": activity_record_doc.get("start_datetime"),
            "end_datetime": activity_record_doc.get("end_datetime"),
            "club_name": club_doc.get("name"),
            "address": club_doc.get("address"),
            "min_level": activity_doc.get("min_level"),
            "max_level": activity_doc.get("max_level"),
            "price_per_person": (
                activity_doc.get("payment_per_person")
                if activity_record_doc.get("activity_type", "") != "Book Court"
                else activity_doc.get("total_price")
            ),
        }

    except Exception as e:
        utils.raise_exception(e=e)


async def check_series_matches_booking(activity_id, category):
    if category == "series game ordinary" or category == "series game extra":
        series_match = mongodb_client[DBInfo.database][CollInfo.match].find_one(
            {"bookingId": activity_id}
        )
        if series_match:
            utils.raise_exception(
                message="You can not delete assigned booking for series match.",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )


async def update_participant_internal(
    activity_join_id: str, club_id: str, update_dict, user
):
    """Update participant"""

    activity_join_info = await database.get_activity_join_given_join_id(
        activity_join_id
    )

    try:
        assert (
            activity_join_info
        ), f"Activity join info not found for activity_join_id: {activity_join_id}"
        assert update_dict, "update_dict is empty"
        update_dict["updatedAt"] = utils.get_current_datetime_in_utc()

        new_amount = 0
        public_url = ""
        create_receipt = False
        if "payment_info" in update_dict.keys():
            for item in update_dict["payment_info"]:
                item["createdAt"] = utils.get_current_datetime_in_utc()
                item["updatedAt"] = utils.get_current_datetime_in_utc()
                if item["payment_service"] == "CREDIT":
                    new_amount += item["amount"]
            create_receipt = True

        calculate_credit = True
        prev_amount = 0
        task = None  # ADD or remove credit. field can be None/ADD/SUB

        if "fully_paid" not in update_dict and "fully_paid" in activity_join_info:
            update_dict["fully_paid"] = activity_join_info["fully_paid"]
        elif "fully_paid" not in update_dict and "fully_paid" not in activity_join_info:
            update_dict["fully_paid"] = False
            activity_join_info["fully_paid"] = False
        elif "fully_paid" in update_dict and "fully_paid" not in activity_join_info:
            activity_join_info["fully_paid"] = update_dict["fully_paid"]

        if update_dict["fully_paid"]:
            calculate_credit = True
        if activity_join_info["fully_paid"]:
            calculate_credit = True
            if update_dict["fully_paid"] is False:
                new_amount = 0

            if "payment_info" in activity_join_info:
                for item in activity_join_info["payment_info"]:
                    if item["payment_service"] == "CREDIT":
                        prev_amount += item["amount"]
        if calculate_credit:
            # Credit alculation and update
            diff = 0  # difference between current and previous amount
            if prev_amount > new_amount:
                # Add credits
                diff = prev_amount - new_amount
                task = "ADD"
                info = await database.update_remaining_credits_db(
                    club_id, activity_join_info["player_ids"][0], diff, task
                )
                await database.refund_credit_to_player(
                    activity_join_info["player_ids"][0], club_id, diff
                )
            elif prev_amount < new_amount:
                # Subtract credits
                diff = new_amount - prev_amount
                task = "SUB"
                info = await database.update_remaining_credits_db(
                    club_id, activity_join_info["player_ids"][0], diff, task
                )
                if info["error"]:
                    _ = await database.update_activity_join_db(
                        activity_join_id,
                        club_id,
                        activity_join_info,
                    )
                else:
                    await database.add_credits_to_player_db(
                        activity_join_info["player_ids"][0],
                        club_id,
                        diff * -1,  # Adding (-)ve credits in club_followers
                    )
                assert info["error"] == False, info["message"]
        if create_receipt:
            fully_paid = update_dict.get("fully_paid", False)
            public_url = await internal.generate_receipt_pdf(
                club_id, activity_join_info, update_dict["payment_info"], fully_paid
            )
            public_combined_url = (
                await internal.generate_combined_receipt_of_each_player_pdf(
                    club_id, activity_join_info, update_dict["payment_info"], fully_paid
                )
            )
            if public_url:
                update_dict["offline_receipt_url"] = public_url
                update_dict["combined_receipt_url"] = public_combined_url

        join_doc = await database.update_activity_join_db(
            activity_join_id,
            club_id,
            update_dict,
        )
        try:
            player_ids = join_doc.get("player_ids")
            activity_record_id = activity_join_info["activity_record_id"]
            # if player_ids and activity_join_id is not None:
            if player_ids and activity_record_id:
                fully_paid = update_dict.get("fully_paid")
                if fully_paid is not None:
                    # Assign status based on fully_paid value
                    status = "PAID" if fully_paid else "UNPAID"
                    mongodb_client[DBInfo.database][CollInfo.users].update_many(
                        {
                            "$and": [
                                {"firebaseUID": {"$in": player_ids}},
                                {"user_history.activityRecordId": activity_record_id},
                            ]
                        },
                        {"$set": {"user_history.$[elem].status": status}},
                        array_filters=[{"elem.activityRecordId": activity_record_id}],
                    )
        except Exception as e:
            utils.raise_exception(e=e)

        if task is not None:
            collection = COLLECTION_ACTIVITY_TYPE[join_doc.get("activity")]
            activity_info = mongodb_client[DBInfo.database][collection].find_one(
                {"_id": ObjectId(join_doc["activity_id"])}
            )
            if activity_info is None:
                return True
            update_detail = {
                "before": {"payment_info": join_doc["payment_info"]},
                "after": {"payment_info": update_dict["payment_info"]},
            }
            impacted_users_detail = [
                {
                    "user_type": "PLAYER",
                    "user_firebase_id": join_doc["player_ids"][0],
                    "activity_join_id": str(join_doc["_id"]),
                }
            ]
            description = (
                "Credit refunded for player."
                if task == "ADD"
                else "Credit used for adding player."
            )
            await internal.create_event_logs_from_activity_record_id(
                club_id=club_id,
                event_type="CREDIT_UPDATED",
                source_title=activity_info.get("title"),
                activity_record_id=join_doc["activity_record_id"],
                source_type=join_doc.get("activity"),
                source_sub_type=activity_info.get("category"),
                logged_in_user=user,
                update_detail=update_detail,  # type: ignore
                description=description,
                impacted_users_detail=impacted_users_detail,  # type: ignore
            )
        # await database.update_fully_paid_db(
        #     join_doc["activity_record_id"],
        #     await fully_paid_check(join_doc["activity_record_id"]),
        # )
        return True, public_url

    except Exception as e:
        utils.raise_exception(e=e)


async def fully_paid_check(activity_record_id: str):
    """Check if all players have paid or if no join requests exist."""
    # Get joins docs with payment_status not in ["PAYMENT_SUCCESS", "PAYMENT_HOLD"] and fully_paid = False
    all_unpaid_join_doc = await database.get_join_doc_for_record_and_payment_status(
        activity_record_id
    )

    # Check if there are no join documents at all
    if not all_unpaid_join_doc:
        # Perform a query to check if any join documents exist for this activity_record_id
        total_joins = mongodb_client[DBInfo.database][
            CollInfo.activity_joins
        ].count_documents(
            {
                "activity_record_id": activity_record_id,
                "removed": {"$ne": True},
                "waiting": {"$ne": True},
            }
        )
        if total_joins == 0:
            return False  # No join documents mean fully_paid is False
    # if unpaid join docs exist then payment is due
    return len(all_unpaid_join_doc) == 0


async def get_all_activities_filter_internal(
    club_id: str,
    start: Optional[int] = None,
    end: Optional[int] = None,
    coach_id: Optional[str] = None,
    activity_type: ACTIVITY_TYPE = "Training",
    limit: Optional[int] = 0,
    skip: Optional[int] = 0,
):
    return await database.get_all_activities_filter_db(
        activity_type=activity_type,
        club_id=club_id,
        start=start,
        end=end,
        coach_id=coach_id,
        limit=limit,
        skip=skip,
    )


async def get_all_activities_filter_v2_internal(
    club_id: str,
    activity_type: ACTIVITY_TYPE,
    start: Optional[int] = None,
    end: Optional[int] = None,
    coach_id: Optional[str] = None,
    limit: Optional[int] = 0,
    skip: Optional[int] = 0,
):
    return await database.get_all_activities_filter_v2_db(
        club_id=club_id,
        activity_type=activity_type,
        start=start,
        end=end,
        coach_id=coach_id,
        limit=limit,
        skip=skip,
    )


async def get_activity_records_for_statistics(
    club_id: str, start_datetime: int, end_datetime: int
):
    """
    Get datewise, week day wise, court wise activity records

    Args:
        club_id (str): club identifier
        start_datetime (int): start date time in milliseconds
        end_datetime (int): end date time in milliseconds
    Returns:
        dict
    """
    pipeline: List[Dict[str, Any]] = [
        {
            "$match": {
                "club_id": club_id,
                "activity_type": "Book Court",
                "start_datetime": {"$gte": start_datetime, "$lte": end_datetime},
            }
        },
        {
            "$project": {
                "activity_id": {"$toString": "$_id"},
                "date": {
                    "$dateToString": {
                        "format": "%Y-%m-%d",
                        "date": {"$toDate": "$start_datetime"},
                    }
                },
                "start_datetime": 1,
                "court_ids": 1,
                "duration": {
                    "$divide": [
                        {"$subtract": ["$end_datetime", "$start_datetime"]},
                        60000,  # Convert milliseconds to hours
                    ]
                },
            }
        },
        {"$unwind": "$court_ids"},
        {
            "$lookup": {
                "from": "transactions",
                "localField": "activity_id",
                "foreignField": "sourceId",
                "as": "transactions",
            }
        },
        {
            "$addFields": {
                "activity_status": {
                    "$cond": {
                        "if": {
                            "$gt": [
                                {
                                    "$size": {
                                        "$filter": {
                                            "input": "$transactions",
                                            "as": "transaction",
                                            "cond": {
                                                "$and": [
                                                    {
                                                        "$eq": [
                                                            "$$transaction.status",
                                                            "PAYMENT_SUCCESS",
                                                        ]
                                                    },
                                                    {
                                                        "$gt": [
                                                            "$$transaction.amount",
                                                            0,
                                                        ]
                                                    },  # Change the value as needed
                                                ]
                                            },
                                        }
                                    }
                                },
                                0,
                            ]
                        },
                        "then": "online",
                        "else": "offline",
                    }
                }
            }
        },
        {
            "$group": {
                "_id": {
                    "date": "$date",
                    "court_ids": "$court_ids",
                    "activity_status": "$activity_status",
                },
                "total_activities": {"$sum": 1},
                "start_datetime": {"$first": "$start_datetime"},
                "total_duration": {"$sum": "$duration"},
            }
        },
        {
            "$addFields": {
                "start_dayOfWeek": {"$dayOfWeek": {"$toDate": "$start_datetime"}}
            }
        },
        {"$sort": {"_id": 1}},
    ]

    activity_records_list = list(
        mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(pipeline)
    )
    return activity_records_list


async def check_bulk_overlapping_activity(
    club_id: str,
    allowed_activities: list,
    start_datetime: int,
    end_datetime: int,
    new_activity_records: List[Dict],
    time_zone: str = "UTC",
):
    new_activity_records_data = sorted(
        new_activity_records, key=lambda x: int(x.get("start_datetime", 0))
    )
    old_activity_records_court = defaultdict(list)
    new_activity_records_court = defaultdict(list)
    for activity in new_activity_records_data:
        new_activity_records_court[activity["court_ids"][0]].append(activity)
    new_activity_court_ids = list(new_activity_records_court.keys())
    old_activity_records = list(
        mongodb_client[DBInfo.database][CollInfo.activity_records]
        .find(
            {
                "club_id": club_id,
                "court_ids": {"$in": new_activity_court_ids},
                "activity_type": {"$in": allowed_activities},
                "start_datetime": {"$gte": start_datetime},
                "end_datetime": {"$lte": end_datetime},
            }
        )
        .sort("start_datetime", 1)
    )
    for activity in old_activity_records:
        old_activity_records_court[activity["court_ids"][0]].append(activity)

    all_overlapping_activities = []
    for court_id in new_activity_court_ids:
        old_activity_records_data = old_activity_records_court.get(court_id, [])
        new_temp_activity_records_data = new_activity_records_court.get(court_id, [])
        new_overlapping_activity = await get_overlap_activity_list(
            old_activity_records_data, new_temp_activity_records_data, time_zone
        )
        if len(new_overlapping_activity) > 0:
            all_overlapping_activities.extend(new_overlapping_activity)
    return all_overlapping_activities


async def get_overlap_activity_list(
    old_activity_records: List[Dict], new_activity_records_data: List[Dict], time_zone
):
    overlapped_activity = []
    i = 0
    j = 0
    old_len = len(old_activity_records)
    new_len = len(new_activity_records_data)
    while i < old_len and j < new_len:
        old_start = int(old_activity_records[i]["start_datetime"])
        old_end = int(old_activity_records[i]["end_datetime"])
        new_start = int(new_activity_records_data[j]["start_datetime"])
        new_end = int(new_activity_records_data[j]["end_datetime"])
        if old_start < new_end and new_start < old_end:
            new_start_formatted_date = await utils.convert_utc_ms_to_timezone_date_str(
                new_start, time_zone
            )
            new_end_formatted_date = await utils.convert_utc_ms_to_timezone_date_str(
                new_end, time_zone
            )
            overlapped_activity.append(
                (new_start_formatted_date, new_end_formatted_date)
            )
            j += 1
        elif new_start >= old_end:
            i += 1
        else:
            j += 1
    return overlapped_activity
