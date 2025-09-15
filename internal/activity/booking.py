import datetime
import time
import uuid
from itertools import chain
from typing import Any, Dict, List, Optional, Union

import pytz
from bson import Decimal128, ObjectId
from fastapi import status
from intervaltree import Interval
from pymongo import UpdateOne
from pymongo.client_session import ClientSession

import database
import external_endpoint
import internal
import schemas
import utils
from CONSTANTS import (
    ACTIVITY_TYPE,
    COLLECTION_ACTIVITY_TYPE,
    DEFAULT_LEVEL_SYSTEM,
    MAX_NOTIFICATIONS_MONTH,
    NOTIFICATION_PAYLOAD_ACTIVITY_TYPE,
    NOTIFICATION_PAYLOAD_MATCH_TYPE,
    CollInfo,
    DBInfo,
)
from database import mongodb_client
from log import logger
from utils import find_weekday_time_occurrences, raise_non_http_exception
from utils.util import is_valid_firebase_id


async def create_booking_db(
    club_id,
    current_user,
    request_body: Union[
        schemas.BookCourt,
        schemas.BookMatch,
        schemas.BookTraining,
        schemas.BookTournament,
    ],
    session=None,
):
    """Create a Booking.

    Args:
        club_id (str) : ID of club.
        request_body: Union[schemas.BookCourt, schemas.BookMatch, schemas.BookTraining]

    Returns:
        {
            "overlap": bool,
            "created": bool,
            "info": overlaps or inserted_id
        }
    """
    current_user_uid = current_user[0]
    # Create rule from information
    rule = await utils.make_rule(request_body.recurrent, request_body.start_datetime)

    # TODO: Set creator_type to staffs or clubs.
    # Set created_by to current_user_uid and creator_type to staffs or clubs
    request_body.created_by = current_user_uid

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
        if time_list == []:
            return {
                "overlap": True,
                "created": False,
                "info": "No activities can be created in the selected timeframe.",
            }
    else:
        time_list = [
            (
                request_body.dict()["start_datetime"],
                request_body.dict()["stop_datetime"],
            )
        ]

    if "coach_id" in request_body.dict():
        pipeline_match = {
            "coach_id": request_body.dict()["coach_id"],
        }
        coach_overlaps = await overlap_in_coach_db(
            request_body.activity, pipeline_match, time_list
        )
        if coach_overlaps:
            coach_info = await internal.get_a_coach_from_db(
                request_body.dict()["coach_id"]
            )
            return {
                "overlap": True,
                "created": False,
                "info": f"Can't create {request_body.activity}. {coach_info.get('name', 'Coach')} is not available for the selected date & time",
            }

    pipeline_match = {
        "club_id": club_id,
    }
    court_id_lists = [(request_body.dict()["court_ids"], item) for item in time_list]
    overlaps = await overlap_in_time_db(pipeline_match, court_id_lists)

    if overlaps:
        return {
            "overlap": True,
            "created": False,
            "info": "Overlaps with other activities.",
        }

    # Update rule
    request_body.recurrent.rule = rule

    # Add title to book court and match only
    if not request_body.title and request_body.activity in ["Book Court", "Match"]:
        request_body.title = await database.generate_title_with_activity_and_users_name(
            request_body.activity, str(request_body.created_by)
        )

    activity_info = request_body.dict(exclude_none=True)
    # convert to Decimal128
    if activity_info.get("individual_amount", None) is not None:
        activity_info["individual_amount"] = Decimal128(
            activity_info["individual_amount"]
        )
    # convert to Decimal128
    if activity_info.get("amount", None) is not None:
        activity_info["amount"] = Decimal128(activity_info["amount"])

    # QT system
    access_code = None
    enable_qt = True
    qt_info = await external_endpoint.qt_system_check(club_id)
    qt_court = False
    for item in activity_info["court_ids"]:
        if qt_info is not None and item in qt_info["objects"].keys():
            qt_court = True
    if qt_info is not None and qt_court:
        access_code = (
            activity_info.get("code")
            if activity_info.get("code", None) is not None
            else await external_endpoint.generate_access_code()
        )
        activity_info["code"] = access_code
        activity_info["qt_requests"] = 1
        activity_info["qt_tasks"] = []
        qt_info["access_code"] = access_code
    else:
        enable_qt = False

    # Create activities
    activity_id, activity_list, book_list = await internal.create_activity_helper(
        club_id,
        request_body.court_ids,
        request_body.dict(),
        activity_info,
        request_body.activity,
        False,
        qt_info=None if not enable_qt else qt_info,
        session=session,
        user=current_user,
    )
    return {
        "overlap": False,
        "created": True,
        "info": {
            "book_id": book_list,
            "activity_id": activity_id,
            "activity_list": activity_list,
        },
    }


async def get_player_booking_info_by_club_db(activity_id: str, booking_activity):
    """Get booking info of player given activity_id and activity type

    Args:
        activity_id: str
        booking_activity: Union[schemas.GetBook(Court/Match/Training/Tournament)]

    Returns:
        booking information
    """

    player_info = await database.get_player_user_id_name_photo_db(
        player_id=booking_activity["created_by"]
    )

    assert player_info is not None, "Player not found."
    return {
        "_id": activity_id,
        "player_id": booking_activity["created_by"],
        "name": player_info["name"],
        "photo_url": player_info["photo_url"],
        "start_datetime": booking_activity["start_datetime"],
        "stop_datetime": booking_activity["stop_datetime"],
        "court_ids": booking_activity["court_ids"],
    }


async def get_booking_info_db(
    activity_id: str, activity: ACTIVITY_TYPE, is_club: bool = True
):
    """Get booking info given activity_id and activity type

    Args:
        activity_id: str
        activity: str
        is_club: bool - To control what players can see vs the club

    Returns:
        booking information
    """

    try:
        booking_activity = mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[activity]
        ].find_one({"_id": ObjectId(activity_id)})

        assert booking_activity, "Activity Not Found"
        booking_activity["_id"] = str(booking_activity["_id"])

        # Retrieve level system data
        club_id_result = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].find_one({"activity_id": activity_id}, {"club_id": 1, "_id": 0})
        if club_id_result:
            club_id = club_id_result.get("club_id")

        # Extract court IDs, min level, and max level
        court_ids_list = booking_activity.get("court_ids", [])
        current_min_level = booking_activity.get("min_level")
        current_max_level = booking_activity.get("max_level")

        # Convert court IDs to ObjectId
        court_id = [ObjectId(court_id) for court_id in court_ids_list]

        # Retrieve court sport types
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
        result = await internal.get_club_info_detail_response(club_id)

        if sport_type:
            matching_system = next(
                (
                    item["system"]
                    for item in result.get("levelSystem", [])
                    if item["sportType"] == sport_type
                ),
                None,
            )
        if matching_system and booking_activity["activity"] != "Book Court":
            # Convert levels using the matching system as the target and default system as the current
            updated_min_level = await database.convert_player_level(
                current_min_level,
                sport_type,
                current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                target_system=matching_system,
            )
            booking_activity["min_level"] = updated_min_level  # Update the min_level
            updated_max_level = await database.convert_player_level(
                current_max_level,
                sport_type,
                current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                target_system=matching_system,
            )
            booking_activity["max_level"] = updated_max_level  # Update the max_level

        return booking_activity

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_current_activity_overlap(time_list, overlap):
    """Removes the time overlap of the activity being updated.

    Args:
        time_list: List of tuples(court id, (start, end))

    Returns:
        overlap: list of tuples containing overlaps
    """
    try:
        for item in time_list:
            for court in item[0]:
                if court in list(overlap.keys()):
                    for time_overlap in overlap[court]:
                        if Interval(item[1][0], item[1][1]) in time_overlap:
                            overlap[court].remove(time_overlap)
                            if len(overlap[court]) == 0:
                                del overlap[court]
        return overlap

    except Exception as e:
        utils.raise_exception(e=e)


async def overlap_in_time_db(pipeline_match, court_id_lists):
    """Find overlap in activities.

    Args:
        pipeline_match: for db query,
        court_id_lists: [[court_ids], start_datetime, end_datetime]

    Returns:
        overlaps: list of lists containing overlaps
    """
    pipeline: List[Dict[str, Any]] = [
        {"$match": pipeline_match},
        {"$unwind": "$court_ids"},
        {"$project": {"court_ids": 1, "start_datetime": 1, "end_datetime": 1}},
        {"$facet": {}},
    ]
    for index, (court_ids, (start_datetime, end_datetime)) in enumerate(court_id_lists):
        match_stage: Dict[str, Any] = {
            "$match": {
                "$and": [
                    {"court_ids": {"$in": court_ids}},
                    {
                        "$or": [
                            {
                                "start_datetime": {"$lt": end_datetime},
                                "end_datetime": {"$gt": start_datetime},
                            },
                            {
                                "start_datetime": {
                                    "$gt": start_datetime,
                                    "$lt": end_datetime,
                                }
                            },
                            {
                                "end_datetime": {
                                    "$gt": start_datetime,
                                    "$lt": end_datetime,
                                }
                            },
                        ]
                    },
                ]
            }
        }
        pipeline[3]["$facet"][f"output{index}"] = [match_stage]

    results = mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
        pipeline
    )
    overlaps = []  # type: ignore
    for result in results:
        for key in result:
            if key.startswith("output"):
                overlaps.extend(
                    [
                        out_doc["court_ids"],
                        out_doc["start_datetime"],
                        out_doc["end_datetime"],
                    ]
                    for out_doc in result[key]
                )
    return overlaps


async def overlap_in_coach_db(activity_type, pipeline_match, coach_id_lists):
    """Find overlap in coach activities.

    Args:
        pipeline_match: for db query,
        coach_id_lists: [[coach_ids], start_datetime, end_datetime]

    Returns:
        overlaps: list of lists containing overlaps
    """
    pipeline: List[Dict[str, Any]] = [
        {"$match": pipeline_match},
        {
            "$project": {
                "coach_id": 1,
                "start_datetime": 1,
                "stop_datetime": 1,
                "activity_id_str": {"$toString": "$_id"},
            }
        },
        {
            "$lookup": {
                "from": CollInfo.activity_records,
                "localField": "activity_id_str",
                "foreignField": "activity_id",
                "as": "activity_records",
            }
        },
        {"$match": {"activity_records": {"$ne": []}}},
        {"$facet": {}},
    ]
    for index, (start_datetime, stop_datetime) in enumerate(coach_id_lists):
        match_stage: Dict[str, Any] = {
            "$match": {
                "$or": [
                    {
                        "start_datetime": {"$lt": stop_datetime},
                        "stop_datetime": {"$gt": start_datetime},
                    },
                    {
                        "start_datetime": {"$lt": start_datetime},
                        "stop_datetime": {"$gt": stop_datetime},
                    },
                    {
                        "start_datetime": start_datetime,
                        "stop_datetime": {"$gt": stop_datetime},
                    },
                    {
                        "start_datetime": {"$lt": start_datetime},
                        "stop_datetime": stop_datetime,
                    },
                ]
            },
        }
        pipeline[4]["$facet"][f"output{index}"] = [match_stage]

    results = mongodb_client[DBInfo.database][
        COLLECTION_ACTIVITY_TYPE[activity_type]
    ].aggregate(pipeline)
    overlaps = []  # type: ignore
    for result in results:
        for key in result:
            if key.startswith("output"):
                overlaps.extend(
                    [
                        out_doc["coach_id"],
                        out_doc["start_datetime"],
                        out_doc["stop_datetime"],
                    ]
                    for out_doc in result[key]
                )
    return overlaps


async def update_recurrence(doc, changes, prev_info, rule):
    """ """
    try:
        # Only update activities without players
        # Check is there is any overlap with the same activity that has not been previously removed due to having players
        old_docs = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "activity_id": doc["activity_id"],
                    "start_datetime": {"$gte": doc["start_datetime"]},
                }
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)

    changes["recurrent"]["rule"] = rule

    # delete qt_bookings if exists
    enable_qt = True
    if doc.get("qt_requests") is not None:
        qt_info = await external_endpoint.qt_system_check(doc["club_id"])
        qt_info["access_code"] = prev_info["code"]
    else:
        enable_qt = False

    # Update
    new_activities = await internal.create_activity_helper(
        doc["club_id"],
        changes["court_ids"],
        changes,
        str(prev_info["_id"]) if prev_info else None,
        changes["activity"],
        True,
        qt_info=None if not enable_qt else qt_info,
    )

    try:
        # Check if any of the document with players is being updated
        start_times = [doc["start_datetime"] for doc in old_docs]
        temp = new_activities
        for item in new_activities:
            if (
                item["start_datetime"] in start_times
                and len(old_docs[start_times.index(item["start_datetime"])]["players"])
                > 0
            ):
                temp.remove(item)

        new_activities = temp

        doc_ids = [doc["_id"] for doc in old_docs if len(doc["players"]) == 0]
        # delete qt bookings that don't have players
        # TODO Optimization possible
        if enable_qt:
            for doc_id in doc_ids:  # Delete all future qt requests
                await external_endpoint.qt_delete_request(
                    qt_info,
                    str(doc_id),
                    prev_info["court_ids"],
                    str(prev_info["_id"]),
                    changes["activity"],
                )
                # mongodb_client[DBInfo.database][CollInfo.activity_records].update_many(
                #     {"_id": {"$in": doc_ids}},
                #     {"$set":{"qt_requests": 21}},
                # )

                mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE[changes["activity"]]
                ].update_one(
                    {"_id": doc["_id"]},
                    {"$set": {"qt_requests": 1}},
                )
        idx = 0
        new_ids = []
        current_doc_count = len(doc_ids)
        if current_doc_count > 0:
            bulk_operations = []
            for item in new_activities:
                new_ids.append(str(doc_ids[idx]))
                filter_query = {"_id": doc_ids[idx]}
                if enable_qt:
                    await external_endpoint.qt_post_request(
                        qt_info,
                        str(doc_ids[idx]),
                        item["court_ids"],
                        item["start_datetime"] / 1000,
                        item["end_datetime"] / 1000,
                    )
                    update_query = {
                        "$set": {
                            "court_ids": item["court_ids"],  # type: ignore
                            "activity_type": item["activity_type"],  # type: ignore
                            "start_datetime": item["start_datetime"],  # type: ignore
                            "end_datetime": item["end_datetime"],  # type: ignore
                            "expire_at": item["expire_at"],  # type: ignore
                            "players": item["players"],  # type: ignore
                            "code": item["code"],  # type: ignore
                            "qt_requests": item["qt_requests"],  # type: ignore
                        }
                    }
                update_query = {
                    "$set": {
                        "court_ids": item["court_ids"],  # type: ignore
                        "activity_type": item["activity_type"],  # type: ignore
                        "start_datetime": item["start_datetime"],  # type: ignore
                        "end_datetime": item["end_datetime"],  # type: ignore
                        "expire_at": item["expire_at"],  # type: ignore
                        "players": item["players"],  # type: ignore
                    }
                }

                bulk_operations.append(UpdateOne(filter_query, update_query))
                idx += 1
                if idx == current_doc_count:
                    break
            if bulk_operations:
                mongodb_client[DBInfo.database][CollInfo.activity_records].bulk_write(
                    bulk_operations
                )

        if current_doc_count > idx:
            ids = list(doc_ids[idx:])

            mongodb_client[DBInfo.database][CollInfo.activity_records].delete_many(
                {"_id": {"$in": ids}, "players": {"$size": 0}}
            )
        if len(new_activities) > idx:
            inserted = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].insert_many(new_activities[idx:])
            new_ids.extend(inserted.inserted_ids)

            # Add new qt activities
            if enable_qt:
                for item_id, item in zip(inserted.inserted_ids, new_activities[idx:]):
                    await external_endpoint.qt_post_request(
                        qt_info,
                        str(item_id),
                        item["court_ids"],
                        item["start_datetime"] / 1000,
                        item["end_datetime"] / 1000,
                    )

        return new_ids
    except Exception as e:
        utils.raise_exception(e=e)


async def update_activity_booking_db(
    activity_type: str, activity_id: str, request_body
):
    try:
        mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[activity_type]
        ].update_one(
            {"_id": ObjectId(activity_id)},
            {"$set": request_body.dict(exclude_none=True)},
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def update_all_activity_records(activity_id, update):
    try:
        mongodb_client[DBInfo.database][CollInfo.activity_records].update_many(
            {"activity_id": activity_id},
            update,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def player_number_checks(registered_players, no_of_players):
    try:
        return no_of_players < registered_players
    except Exception as e:
        utils.raise_exception(e=e)


async def update_expire_at(
    activity_id, start_datetime, auto_cancel_time, min_no_player
):
    try:
        activities = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {"activity_id": activity_id},
                {"expire_at": 1, "players": 1, "activity_type": 1, "activity_id": 1},
            )
        )
        for idx in activities:
            if idx["activity_type"] == "Match" and len(idx["players"]) >= 4:
                continue
            if len(idx["players"]) < min_no_player:
                idx["expire_at"] = await internal.create_expiration_date(
                    start_datetime, auto_cancel_time, min_no_player
                )
            else:
                idx["expire_at"] = None

        update_operations = [
            UpdateOne(
                {"_id": doc["_id"]},
                {"$set": {"expire_at": doc["expire_at"]}},
            )
            for doc in activities
        ]
        if update_operations:
            mongodb_client[DBInfo.database][CollInfo.activity_records].bulk_write(
                update_operations
            )
    except Exception as e:
        utils.raise_exception(e=e)


async def update_field_check(requested_values, previous_values):
    for item in previous_values.keys():
        if (
            requested_values
            and (item in requested_values.keys())
            and (requested_values[item] != previous_values[item])
        ):
            return True
    return False


async def update_booking_db(
    club_id: str,
    request_body: Union[
        schemas.UpdateBookCourt,
        schemas.UpdateBookMatch,
        schemas.UpdateBookTraining,
        schemas.UpdateBookTournament,
    ],
    activity_records_id: str,
):
    # flake8: noqa: C901
    """Update a booking.

    Args:
        club_id (str) : ID of club
        request_body: Union[schemas.UpdateBookCourt, schemas.UpdateBookMatch, schemas.UpdateBookTraining, schemas.UpdateBookTournament]
        activity_records_id: str

    Returns:
        {
            overlap: bool
            data: list
        }
    """

    # Find activity records id start time
    doc = await internal.get_one_activitydb(activity_records_id)

    try:
        update_matchmaking = False
        assert (
            doc is not None
        ), f"Could not find activity record for {activity_records_id}"

        # previous information from database
        prev_info = mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[doc["activity_type"]]
        ].find_one({"_id": ObjectId(doc["activity_id"])})

        assert prev_info is not None, f"Could not find booking for {doc['activity_id']}"
        prev_info["_id"] = str(prev_info["_id"])

        # Additional checks
        validity = False
        if prev_info["activity"] in ["Training", "Tournament"] and request_body.no_of_players != prev_info["no_of_players"]:  # type: ignore
            all_prev_docs = list(
                mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                    {
                        "activity_id": doc["activity_id"],
                        "start_datetime": {"$gte": doc["start_datetime"]},
                    }
                )
            )
            for item in all_prev_docs:
                validity = await player_number_checks(len(item["players"]), request_body.no_of_players)  # type: ignore

                assert (
                    not validity
                ), "Number of registered players greater than maximum number of players."

        # Update tournament matchmaking
        if prev_info["activity"] == "Tournament":
            if request_body.number_of_rounds != prev_info["number_of_rounds"] or request_body.no_of_players != prev_info["no_of_players"] or request_body.number_of_points != prev_info["number_of_points"]:  # type: ignore
                # Get all future activity_records
                future_records = list(
                    mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                        {
                            "activity_id": doc["activity_id"],
                            "start_datetime": {"$gte": doc["start_datetime"]},
                        },
                        {"_id": {"$toString": "$_id"}},
                    )
                )
                if prev_info["tournament_type"] == "Mexicano":
                    round_number = request_body.number_of_rounds  # type: ignore
                else:
                    round_number = int(request_body.no_of_players) - 1  # type: ignore

                mongodb_client[DBInfo.database][
                    CollInfo.tournament_matchmakings
                ].update_many(
                    {
                        "activity_record_id": {
                            "$in": [item["_id"] for item in future_records]
                        }
                    },
                    {"$set": {"record.no_rounds": round_number, "record.number_of_points": int(request_body.number_of_points), "record.max_players": int(request_body.no_of_players)}},  # type: ignore
                )

                if request_body.no_of_players == len(doc["players"]):  # type: ignore
                    update_matchmaking = True

        # Check if any update is required in activity_records collection
        activity_records_fields = {
            "activity": False,
            "stop_datetime": False,
            "start_datetime": False,
            "recurrent": False,
            "court_ids": False,
            "cancellation": False,
        }

        changes = {}
        for item in activity_records_fields:  # ignore: type
            field_flag = (
                item in request_body.dict().keys()
                and item in prev_info.keys()
                and request_body.dict()[item] != prev_info[item]
            )
            if (
                item in request_body.dict().keys()
                and item
                in [
                    "recurrent",
                    "cancellation",
                ]
                and item in prev_info.keys()
            ):
                field_flag = await update_field_check(
                    request_body.dict()[item], prev_info[item]
                )  #  Check nested field for change

            if field_flag:
                changes[item] = request_body.dict()[item]
                activity_records_fields[item] = True

            else:
                changes[item] = prev_info[item] if item in prev_info.keys() else None
                if item == "start_datetime":
                    changes[item] = doc["start_datetime"]

        if (
            prev_info["activity"] == "Training"
            and request_body.dict()["coach_id"] != prev_info["coach_id"]
        ):
            coach_time_list = [
                (
                    prev_info["start_datetime"],
                    prev_info["stop_datetime"],
                )
            ]
            pipeline_match = {
                "coach_id": request_body.dict()["coach_id"],
            }
            coach_overlaps = await internal.overlap_in_coach_db(
                "Training", pipeline_match, coach_time_list
            )
            if coach_overlaps:
                coach_info = await internal.get_a_coach_from_db(
                    request_body.dict()["coach_id"]
                )
                assert (
                    False
                ), f"Can't create Training. {coach_info.get('name', 'Coach')} is not available for the selected date & time"
        # Check for overlaps in case of court change
        if activity_records_fields["court_ids"]:
            pipeline_match = {
                "club_id": doc["club_id"],
                "_id": {"$nin": [ObjectId(activity_records_id)]},
            }
            time_list = [
                (
                    doc["start_datetime"],
                    doc["end_datetime"],
                )
            ]

            court_id_lists = [(changes["court_ids"], item) for item in time_list]
            overlaps = await overlap_in_time_db(pipeline_match, court_id_lists)
            assert not overlaps, "Time overlap with other activities."

    except Exception as e:
        utils.raise_exception(e=e)

    new_ids: List[str] = []

    if (
        activity_records_fields["court_ids"] == True
        or activity_records_fields["recurrent"] == True
    ):
        if prev_info["activity"] == "Tournament":  # type: ignore
            if request_body.court_ids != prev_info["court_ids"]:  # type: ignore
                if request_body.no_of_players == len(doc["players"]):  # type: ignore
                    update_matchmaking = True
                # Get all future activity_records
                future_records = list(
                    mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                        {
                            "activity_id": doc["activity_id"],
                            "start_datetime": {"$gte": doc["start_datetime"]},
                        },
                        {"_id": {"$toString": "$_id"}},
                    )
                )
                mongodb_client[DBInfo.database][
                    CollInfo.tournament_matchmakings
                ].update_many(
                    {
                        "activity_record_id": {
                            "$in": [item["_id"] for item in future_records]
                        }
                    },
                    {"$set": {"record.court_ids": request_body.court_ids}},  # type: ignore
                )

    if activity_records_fields["court_ids"] == True:
        # delete qt_bookings if exists
        enable_qt = True
        if prev_info.get("qt_requests") is not None:  # type: ignore
            qt_info = await external_endpoint.qt_system_check(doc["club_id"])  # type: ignore
            qt_info["access_code"] = prev_info["code"]  # type: ignore
        else:
            enable_qt = False

        if not enable_qt:
            update = {
                "$set": {
                    "court_ids": changes["court_ids"],
                }
            }
        else:
            update = {
                "$set": {
                    "court_ids": changes["court_ids"],
                    "qt_requests": 1,
                }
            }
            mongodb_client[DBInfo.database][
                COLLECTION_ACTIVITY_TYPE[prev_info["activity"]]  # type: ignore
            ].update_one(
                {"_id": ObjectId(prev_info["_id"])},  # type: ignore
                {"$set": {"qt_requests": 1}},
            )
        await update_all_activity_records(prev_info["_id"], update)  # type: ignore

        # Create qt when there is no change in recurrence
        if enable_qt:
            added_court_ids = [court_id for court_id in changes["court_ids"] if court_id not in prev_info["court_ids"]]  # type: ignore
            removed_court_ids = [court_id for court_id in prev_info["court_ids"] if court_id not in changes["court_ids"]]  # type: ignore
            book_items = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].find(
                {"activity_id": str(prev_info["_id"])},  # type: ignore
                {"_id": 1, "start_datetime": 1, "end_datetime": 1},
            )
            for book_item in book_items:
                await external_endpoint.qt_delete_request(
                    qt_info, str(book_item["_id"]), removed_court_ids, str(prev_info["_id"]), prev_info["activity"]  # type: ignore
                )
                await external_endpoint.qt_post_request(
                    qt_info,
                    str(book_item["_id"]),
                    added_court_ids,
                    book_item["start_datetime"] / 1000,
                    book_item["end_datetime"] / 1000,
                )

    if (
        activity_records_fields["cancellation"] == True
        and prev_info
        and prev_info["activity"] != "Book Court"
    ):
        await update_expire_at(
            doc["activity_id"],
            doc["start_datetime"],
            changes["cancellation"]["auto_cancel_time"],
            changes["cancellation"]["min_no_player"],
        )
    await update_activity_booking_db(doc["activity_type"], prev_info["_id"], request_body)  # type: ignore
    if update_matchmaking:
        await internal.tournament_matchmaking_helper(
            activity_records_id, create_summary=False, override=True
        )
    return {
        "overlap": False,
        "data": new_ids,
        "message": "Updated booking successfully.",
    }


# --------------------- #
#     Description       #
# --------------------- #
async def create_description_db(
    club_id: str,
    request_body: schemas.PostFrontendDescription,
):
    """Create a description.

    Args:
        club_id: str
        request_body: schemas.BookCourt

    Returns:
        dictionary
    """

    try:
        desc_dict = request_body.dict()
        desc_dict["club_id"] = club_id
        return mongodb_client[DBInfo.database][CollInfo.descriptions].insert_one(
            desc_dict
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_description_db(club_id: str):
    """Get all description name and id. (Training, Tournament)

    Args:
        club_id: str

    Returns:
        list of tuples of description id and title
    """

    try:
        descs = list(
            mongodb_client[DBInfo.database][CollInfo.descriptions].find(
                {"club_id": club_id}
            )
        )

        for desc in descs:
            desc["_id"] = str(desc["_id"])

        return descs

    except Exception as e:
        utils.raise_exception(e=e)


async def get_description_db(description_id: str):
    """Get description given the description_id. (Training, Tournament)

    Args:
        description_id: str

    Returns:
        description
    """

    try:
        out = mongodb_client[DBInfo.database][CollInfo.descriptions].find_one(
            {"_id": ObjectId(description_id)}, {"description": 1, "club_id": 1}
        )

        assert out is not None, "Description not found"
        return out

    except Exception as e:
        utils.raise_exception(e=e)


async def delete_a_description_db(description_id: str):
    """Delete description with the given description_id.

    Args:
        description_id: str

    Returns:
        pymongo.results.DeleteResult
    """

    try:
        out = mongodb_client[DBInfo.database][CollInfo.descriptions].delete_one(
            {"_id": ObjectId(description_id)}
        )

        assert (
            out.deleted_count == 1
        ), f"Description not found with ID: {description_id}"
        return out

    except Exception as e:
        utils.raise_exception(e=e)


# ----------------------- #
#      Expiration         #
# ----------------------- #
async def add_expiration_date(request_body):
    """Checks if an expiration date needs to be added. Returns the datetime object or None.

    Args:
        request_body (schemas.UpdateBookTraining)

    Returns:
        datetime object or None
    """
    if request_body.no_of_players >= request_body.cancellation.min_no_player:
        # request_body.expire_at = None
        return None

    auto_cancel = await utils.milliseconds_to_UTC(
        request_body.start_datetime - request_body.cancellation.auto_cancel_time
    )
    auto_cancel = "T".join(auto_cancel.split(" "))
    # request_body.expire_at = datetime.datetime.strptime(auto_cancel, "%Y-%m-%dT%H:%M:%S")
    return datetime.datetime.strptime(auto_cancel, "%Y-%m-%dT%H:%M:%S")


async def share_tournament_db(activity_records_id: str):
    """Get information to share tournament.

    Args:
        activity_records_id: str

    Returns:
        schemas.ShareTournament
    """

    activity = mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
        {"_id": ObjectId(activity_records_id)}
    )
    assert activity is not None, "Activity not found"

    activity["players"] = (
        [] if "players" not in activity.keys() else activity["players"]
    )
    book_info = mongodb_client[DBInfo.database][CollInfo.tournaments].find_one(
        {"_id": ObjectId(activity["activity_id"])},
        {"start_datetime": 1, "min_level": 1, "max_level": 1, "no_of_players": 1},
    )
    club_info = mongodb_client[DBInfo.database][CollInfo.clubs].find_one(
        {"_id": activity["club_id"]}, {"name": 1, "address": 1}
    )
    assert club_info is not None, "Club not found"
    assert book_info is not None, "Booking not found"

    # Retrieve level system data using the club_id
    club_id = activity.get("club_id")
    assert club_id, "Club ID Not Found"

    # Extract court IDs, min level, and max level from booking info
    court_ids_list = activity.get("court_ids", [])
    current_min_level = book_info.get("min_level")
    current_max_level = book_info.get("max_level")

    # Convert court IDs to ObjectId
    court_id = [ObjectId(court_id) for court_id in court_ids_list]

    # Retrieve court sport types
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
    result = await internal.get_club_info_detail_response(club_id)

    if sport_type:
        matching_system = next(
            (
                item["system"]
                for item in result.get("levelSystem", [])
                if item["sportType"] == sport_type
            ),
            None,
        )
        if matching_system:
            # Convert levels using the matching system as the target and default system as the current
            updated_min_level = await database.convert_player_level(
                level=current_min_level,
                sport_type=sport_type,
                current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                target_system=matching_system,
            )

            updated_max_level = await database.convert_player_level(
                level=current_max_level,
                sport_type=sport_type,
                current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                target_system=matching_system,
            )

            # Update the book_info with the converted levels
            book_info["min_level"] = updated_min_level
            book_info["max_level"] = updated_max_level

    return {
        "name": club_info.get("name"),
        "address": club_info.get("address"),
        "timestamp": book_info.get("start_datetime"),
        "min_level": book_info.get("min_level"),
        "max_level": book_info.get("max_level"),
        "player_required": (
            book_info.get("no_of_players") - len(activity.get("players"))
        ),
        "link": activity.get("activity_id"),
    }


############################
#       Join Request       #
############################
async def get_requests_list_db(activity_record_id: str, activity: str):
    """Get all join requests.

    Args:
        activity_record_id: str

    Returns:
        Union[str, List[str]]
    """
    try:
        players = list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {
                    "activity_record_id": activity_record_id,
                    "activity": activity,
                    "payment_method": "PAY LATER",
                    "join_request": "PENDING",
                },
                {"team": 1, "player_ids": 1},
            )
        )
        if players:
            activity_joins = []
            for player in players:
                if player["team"]:
                    activity_joins.append(
                        {
                            "activity_joins_id": str(player["_id"]),
                            "player_infos": [
                                await internal.get_player_info(player["player_ids"][0]),
                                await internal.get_player_info(player["player_ids"][1]),
                            ],
                        }
                    )
                else:
                    activity_joins.append(
                        {
                            "activity_joins_id": str(player["_id"]),
                            "player_infos": [
                                await internal.get_player_info(player["player_ids"][0])
                            ],
                        }
                    )
            return activity_joins
        else:
            return []
    except Exception as e:
        utils.raise_exception(e=e)


############################
#        Wait List         #
############################
async def get_wait_list_db(activity_record_id: str, activity: str):
    """Get all players waiting to join.

    Args:
        activity_record_id: str

    Returns:
        Union[str, List[str]]
    """
    try:
        players = list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {
                    "activity_record_id": activity_record_id,
                    "activity": activity,
                    "waiting": True,
                    "removed": {"$ne": True},
                    "join_request": "PENDING",
                },
                {"team": 1, "player_ids": 1},
            )
        )
        if players:
            activity_joins = []
            for player in players:
                if player["team"]:
                    activity_joins.append(
                        {
                            "activity_joins_id": str(player["_id"]),
                            "player_infos": [
                                await internal.get_player_info(player["player_ids"][0]),
                                await internal.get_player_info(player["player_ids"][1]),
                            ],
                        }
                    )
                else:
                    activity_joins.append(
                        {
                            "activity_joins_id": str(player["_id"]),
                            "player_infos": [
                                await internal.get_player_info(player["player_ids"][0])
                            ],
                        }
                    )
            return activity_joins
        else:
            return []
    except Exception as e:
        utils.raise_exception(e=e)


async def expire_at_check(activity_record_id: str):
    activity_record = mongodb_client[DBInfo.database][
        CollInfo.activity_records
    ].find_one(
        {"_id": ObjectId(activity_record_id)},
        {
            "activity_id": 1,
            "activity_type": 1,
            "expire_at": 1,
            "players": 1,
            "start_datetime": 1,
        },
    )
    activity_booking = mongodb_client[DBInfo.database][COLLECTION_ACTIVITY_TYPE[activity_record["activity_type"]]].find_one(  # type: ignore
        {"_id": ObjectId(activity_record["activity_id"])},  # type: ignore
        {"cancellation": 1},
    )
    if "cancellation" in activity_booking.keys() and activity_booking["cancellation"] is not None:  # type: ignore
        if activity_record["activity_type"] != "Book Court" and len(activity_record["players"]) >= activity_booking["cancellation"]["min_no_player"]:  # type: ignore
            mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
                {"_id": ObjectId(activity_record_id)},
                {"$set": {"expire_at": None}},
            )
    elif activity_record["activity_type"] == "Match" and activity_record["expire_at"] is not None:  # type: ignore
        # if activity_record["start_datetime"] <= await utils.current_utc_timestamp_in_milliseconds():  # type: ignore
        #     mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
        #         {"_id": ObjectId(activity_record_id)},
        #         {"$set": {"expire_at": None}},
        #     )
        if len(activity_record["players"]) < 4:  # type: ignore
            mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
                {"_id": ObjectId(activity_record_id)},
                {"$set": {"expire_at": None}},
            )
    if activity_record["activity_type"] == "Match" and len(activity_record["players"]) == 4:  # type: ignore
        mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
            {"_id": ObjectId(activity_record_id)},
            {
                "$set": {
                    "expire_at": datetime.datetime.now(datetime.timezone.utc)
                    + datetime.timedelta(hours=3)
                }
            },
        )


async def update_join_request_db(activity_joins_id: str, req: str):
    """Update a request to "ACCEPTED" or "REJECTED".

    Args:
        activity_joins_id: str
        req: str
    """
    try:
        activity_joins_doc = mongodb_client[DBInfo.database][
            CollInfo.activity_joins
        ].find_one_and_update(
            {
                "_id": ObjectId(activity_joins_id),
            },
            {"$set": {"fully_paid": False, "join_request": req}},
        )

        if activity_joins_doc is None:
            return []

        # Update activity_records
        if req == "ACCEPTED":
            mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
                {
                    "_id": ObjectId(activity_joins_doc["activity_record_id"]),
                },
                {
                    "$push": {
                        "players": (
                            activity_joins_doc["player_ids"]
                            if activity_joins_doc["team"]
                            else activity_joins_doc["player_ids"][0]
                        )
                    },
                },
            )
            if activity_joins_doc["activity"] == "Tournament":
                await internal.tournament_matchmaking_helper(
                    activity_joins_doc["activity_record_id"], True
                )
            if activity_joins_doc["activity"] in ["Training", "Tournament"]:
                await expire_at_check(activity_joins_doc["activity_record_id"])

            # Add player to chat channel
            await database.update_chatchannel_player_infos_db(
                activity_joins_doc["activity_record_id"],
                await database.get_chat_players_info(activity_joins_doc["player_ids"]),
            )

        # NOTIFICATION SECTION
        # Flatten player_ids
        activity_type = activity_joins_doc["activity"]
        activity_record_id = activity_joins_doc["activity_record_id"]
        activity_id = activity_joins_doc["activity_id"]
        flatten_player_ids = activity_joins_doc["player_ids"]

        # Get Activity Details
        activity_booking = None
        if activity_type == "Tournament":
            activity_booking = await database.get_tournament_details_for_notif_db(
                activity_id=activity_id
            )
        elif activity_type == "Training":
            activity_booking = await database.get_training_details_for_notif_db(
                activity_id=activity_id
            )
        elif activity_type == "Book Court":
            activity_booking = await database.get_booking_details_for_notif_db(
                activity_id=activity_id
            )
        elif activity_type == "Match":
            activity_booking = await database.get_match_details_for_notif_db(
                activity_id=activity_id
            )
        assert activity_booking, "Could not find activity details."

        # Get all player info of this tournament
        player_infos = await database.get_players_info_for_notification(
            player_ids=flatten_player_ids
        )

        assert player_infos, "Could not find player infos."
        club_info = await database.get_club_name_photo_db(activity_joins_doc["club_id"])
        assert club_info, "Could not find club info."

        # Notification settings
        player_infos = await internal.notification_filter(
            activity_joins_doc["club_id"],
            club_info["timezone"],
            player_infos,
            "",
        )
        if player_infos == []:
            return activity_joins_doc["player_ids"]

        # Send notification to all players
        for player_info in player_infos:
            # title with club name and date time with club_info timezone
            player_info["title"] = f"{club_info['name']}"
            translate_join_request = {
                "club_name": club_info["name"],
                "activity_type": activity_type,
                "join_request": req.lower(),
                "lang": player_info.get("lang", "en"),
                "translation_type": "UPDATE_JOIN_REQUEST",
            }
            translate_join_request = schemas.TranslationDict(
                **translate_join_request
            ).dict()
            player_info["body"] = utils.translator.translate(translate_join_request)
            player_info["imageUrl"] = club_info["photo_url"]

            player_info["payload"] = {
                "id": activity_record_id,
                "type": NOTIFICATION_PAYLOAD_ACTIVITY_TYPE.get(activity_type),
                "email": club_info["email"],
                "profileType": "club",
                "club_id": activity_joins_doc["club_id"],
            }

            if activity_booking.get("activity", "") == "Tournament":
                match_type = activity_booking.get("tournament_type", "")
                player_info["payload"][
                    "matchType"
                ] = NOTIFICATION_PAYLOAD_MATCH_TYPE.get(match_type)
            elif activity_booking.get("activity", "") == "Training":
                player_info["payload"]["matchType"] = "training"
            elif activity_booking.get("activity", "") == "Book Court":
                player_info["payload"]["matchType"] = "booking"
            elif activity_booking.get("activity", "") == "Match":
                player_info["payload"]["matchType"] = activity_booking.get(
                    "match_type", ""
                )
        await database.create_send_same_notifications_to_players(
            notifications_list=player_infos
        )

        return activity_joins_doc["player_ids"]
    except Exception as e:
        utils.raise_exception(e=e)


###################
#   Player List   #
###################
async def get_player_list_db(activity_record_id: str):
    """Get players list from activity records.

    Args:
        activity_record_id: str
    """
    try:
        # Get players
        players = mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"_id": ObjectId(activity_record_id)}, {"players": 1}
        )
        assert players is not None, "Could not find players for this activity."

        player_ids = players.get("players", [])
        player_infos = []
        for player in player_ids:
            player_infos.append(await internal.get_player_info(player))

        if player_ids:
            player_id_to_payment_status = await database.get_player_payment_info(
                activity_record_id, player_ids
            )

            for player_info in player_infos:
                player_info["paid"] = player_id_to_payment_status[
                    player_info["player_id"]
                ]

        return player_infos
    except Exception as e:
        utils.raise_exception(e=e)


#################
#   Lock Slot   #
#################
async def lock_slot_db(
    activity_record_id: str, names: List[List[str]], activity_type: Optional[str]
):
    """Locks a spot for a player or a team.

    Args:
        activity_record_id: str
        names: Optional[List[str]]
    """

    try:
        # Get Activity Record
        activity_record = await database.get_activity_record_players_count(
            activity_record_id=activity_record_id
        )
        assert activity_record is not None, "Could not find activity_record."
        activity_type = activity_record.get("activity_type")

        # Get Activity Details
        activity_booking = None
        if activity_type == "Tournament":
            activity_booking = await database.get_tournament_details_for_notif_db(
                activity_id=activity_record.get("activity_id", "")
            )
        elif activity_type == "Training":
            activity_booking = await database.get_training_details_for_notif_db(
                activity_id=activity_record.get("activity_id", "")
            )
        elif activity_type == "Match":
            assert (
                len(activity_record.get("players", [])) > 0
            ), "First player cannot be locked."
            assert (
                len(activity_record.get("players", [])) + len(names) <= 4
            ), "Match can have maximum 4 players."
            activity_booking = await database.get_match_details_for_notif_db(
                activity_id=activity_record.get("activity_id", "")
            )
            if activity_booking:
                activity_booking["no_of_players"] = 4

        assert activity_booking is not None, "Could not find activity details."

        # Check if activity has already started or passed
        assert (
            activity_record.get("end_datetime", 0)
            > await utils.current_utc_timestamp_in_milliseconds()
        ), "Activity has passed."
        # Check if activity is full
        assert (
            len(activity_record.get("players", [])) < activity_booking["no_of_players"]
        ), "Activity is full."

        # Check if new players + current players is greater than tournament no of players
        if activity_type == "Match":
            # Flatten names list for matches
            names = [[name] for name in chain.from_iterable(names)]  # Line 33
            # Check if match has reached its maximum number of players (4)
            assert (
                len(names) + len(activity_record.get("players", [])) <= 4
            ), f"Added players({len(names)}) + current players({len(activity_record.get('players', []))}) is greater than the maximum number of players (4) for a match."
        else:
            # Check if new players + current players is greater than the total number of players allowed for the activity
            assert (
                len(names) + len(activity_record.get("players", []))
                <= activity_booking["no_of_players"]
            ), f"Added players({len(names)}) + current players({len(activity_record.get('players', []))}) is greater than total no. of players({activity_booking['no_of_players']})."

        is_team = activity_booking.get("tournament_type", "").startswith("Team")
        # Check if tournament type and player_ids structure is correct
        for item in names:
            if is_team:
                assert len(item) == 2, "Add 2 names in inner list for Team Americano."
            else:
                assert len(item) == 1, "Add 1 name in inner list for Activity."

        # Flatten lock slot list
        flatten_names = [name.strip() for name in chain.from_iterable(names)]
        assert "" not in flatten_names, "Name can't be empty."
        flatten_activity_record_players = (
            list(map(str, chain.from_iterable(activity_record["players"])))
            if is_team
            else activity_record["players"]
        )
        # get number of firebaseIDs in flatten_activity_record_players
        real_player_num = len(
            [
                item
                for item in flatten_activity_record_players
                if not item.startswith("__lock_slot__")
            ]
        )

        all_flatten_players = flatten_names + flatten_activity_record_players

        # Generate lock slot from names
        existing_nums = [
            int(item[13:16])
            for item in flatten_activity_record_players
            if item.startswith("__lock_slot__")
        ]

        curr_num = len(flatten_activity_record_players)

        flatten_locked_slots: List[str] = []
        # Generate next number
        for name in flatten_names:
            for i in range(curr_num + 1, 0, -1):
                if i not in existing_nums:
                    curr_num += 1
                    existing_nums.append(i)

                    # Generate lock slot
                    flatten_locked_slots.append(
                        f"__lock_slot__{str(i).zfill(3)}__{name}"
                    )
                    break

        assert len(flatten_locked_slots) == len(
            flatten_names
        ), "Could not generate lock slots."

        # Replace names with lock slots if name matches
        for name_list in names:
            for ls in flatten_locked_slots[:]:
                if ls.endswith(name_list[0].strip()):
                    name_list[0] = ls
                    flatten_locked_slots.remove(ls)

                elif is_team and ls.endswith(name_list[1].strip()):
                    name_list[1] = ls
                    flatten_locked_slots.remove(ls)

        # Create activity_joins documents
        participant = []
        join_documents_to_insert = []
        for item in names:
            participant.append(list(item) if is_team else item[0])
            join_documents_to_insert.append(
                {
                    "club_id": activity_record["club_id"],
                    "activity_record_id": activity_record_id,
                    "activity_id": activity_record["activity_id"],
                    "activity": activity_type,
                    "player_ids": [participant[-1]] if not is_team else participant[-1],
                    "team": is_team,
                    "game_lead": (
                        True if len(activity_record.get("players", [])) == 0 else False
                    ),
                    "position": (
                        1
                        if len(activity_record.get("players", [])) == 0
                        else len(activity_record.get("players", [])) + 1
                    ),
                    "payment_method": activity_booking.get("payment"),
                    "payment_status": "PENDING",
                    "amount": activity_booking.get("payment_per_person"),
                    "join_request": "ACCEPTED",
                    "waiting": False,
                    "invited": False,
                    "removed": False,
                    "fully_paid": True if activity_type == "Match" else False,
                    "payment_info": [],
                    "description": "Added through lock slot.",
                }
            )

        # Add players to activity_record
        update_act_rec = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].update_one(
            {"_id": ObjectId(activity_record_id)},
            {
                "$push": {"players": {"$each": participant}},
            },
        )
        assert (
            update_act_rec.modified_count == 1
        ), "Players not added to activity_record."

        # Add players to activity_joins
        created_act_join = await database.insert_players_to_activity_joins_db(
            join_documents_to_insert
        )

        assert len(created_act_join.inserted_ids) == len(
            join_documents_to_insert
        ), "Players not added to activity_joins."

        # Add to guest_users
        for item in flatten_names:  # type: ignore
            guest_insert = await database.insert_guest_user_activity(
                activity_record["club_id"], item, activity_record_id
            )
            if not guest_insert.upserted_id or guest_insert.modified_count == 0:
                logger.info(
                    "Could not add to guest user to history. Someone with same name already exists."
                )

        if activity_type == "Tournament":
            # Update tournament matchmaking
            await internal.tournament_matchmaking_helper(activity_record_id, True)

        # Check expire_at
        await expire_at_check(activity_record_id)

        # NOTIFICATION SECTION
        curren_num_players = (
            len(all_flatten_players) // 2 if is_team else len(all_flatten_players)
        )

        # If Activity is full, send notification to all players
        if (
            curren_num_players == activity_booking["no_of_players"]
            and real_player_num > 0
        ):
            # Get all player info of this tournament
            player_infos = await database.get_players_info_for_notification(
                player_ids=all_flatten_players
            )
            if not player_infos:
                return {
                    "players": participant,
                    "message": "Locked slot for players successfully.",
                }
            # # Get last players image who joined from player_infos
            # last_player_image = ""
            # last_player_name = ""
            # for player_info in player_infos:
            #     if player_firebase_ids[-1] == player_info.get("firebaseUID", ""):
            #         last_player_name = player_info.get("name", "")
            #         last_player_image = player_info.get("imageUrl", "")
            #         break

            # Get creator info
            club_info = await database.get_club_name_photo_db(
                club_id=activity_record["club_id"]
            )

            # Notification settings
            player_infos = await internal.notification_filter(
                activity_record["club_id"],
                club_info["timezone"],
                player_infos,
                "",
            )
            if player_infos == []:
                return {
                    "players": participant,
                    "message": "Locked slot for players successfully.",
                }

            # Send notification to all players
            for player_info in player_infos:
                player_info["title"] = club_info["name"]
                translate_activity_full = {
                    "activity_type": activity_type,
                    "lang": player_info.get("lang", "en"),
                    "translation_type": "ACTIVITY_FULL",
                }
                translate_activity_full = schemas.TranslationDict(
                    **translate_activity_full
                ).dict()
                player_info["body"] = utils.translator.translate(
                    translate_activity_full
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
                notifications_list=player_infos
            )

        return {
            "players": participant,
            "message": "Locked slot for players successfully.",
        }

    except Exception as e:
        utils.raise_exception(e=e)


##############################
#    Available court list    #
##############################
async def get_all_available_courts_db(
    club_id: str, start_datetime: int, end_datetime: int
):
    """Get all available courts of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of available Court documents of a club from the database.
            List[schemas.Court]
    """

    try:
        court_infos = list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {"club_id": club_id, "removed": {"$ne": True}}
            )
        )
        for court in court_infos:
            court["_id"] = str(court["_id"])

        activity_record_infos = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "club_id": club_id,
                    # "start_datetime": {"$gte": start_datetime, "$lte": end_datetime},
                    "start_datetime": {"$lt": end_datetime},
                    "end_datetime": {"$gt": start_datetime},
                },
                {"court_ids": 1},
            )
        )
        court_ids = []
        if activity_record_infos:
            for item in activity_record_infos:
                court_ids.extend(item["court_ids"])

        return [court for court in court_infos if str(court["_id"]) not in court_ids]
    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_info(player_id: str):
    """
    Get player name and photo_url

    Args:
        player_id: str

    Returns:
        {
            "player_id": "string",
            "name": "string",
            "photo_url": "string"
        }
    """

    try:
        if player_id.startswith("__lock_slot__"):
            return {"player_id": player_id, "name": player_id[18:], "photo_url": ""}
        out = await database.get_player_user_id_name_photo_db(player_id)
        return {
            "player_id": player_id,
            "name": out.get("name") if out else "USER_DOES_NOT_EXIST",
            "photo_url": out.get("photo_url") if out else None,
        }
    except Exception as e:
        utils.raise_exception(e=e)


async def get_court_info(court_id: str):
    """
    Get court name

    Args:
        court_id: str

    Returns:
        {
            "court_id": "string",
            "name": "string",
        }
    """

    if not ObjectId.is_valid(court_id):
        return {
            "court_id": court_id,
            "name": "Invalid Court ID",
        }

    try:
        out = mongodb_client[DBInfo.database][CollInfo.courts].find_one(
            {"_id": ObjectId(court_id)},
            {"name"},
        )
        assert out is not None, "Could not find court info."
        return {
            "court_id": court_id,
            "name": out["name"],
        }
    except Exception as e:
        utils.raise_exception(e=e)


async def get_court_info_map_list(court_ids: List[str]):
    """Get court information as a map.

    Args:
        court_ids: List[str]

    Returns:
        Dict[str, dict]: A map of court information where the key is the court ID and the value is the court object.
    """

    try:
        invalid_ids = []
        valid_ids = []

        for court_id in court_ids:
            if ObjectId.is_valid(court_id):
                valid_ids.append(ObjectId(court_id))
            else:
                invalid_ids.append(court_id)

    except Exception as e:
        utils.raise_exception(e=e)

    court_infos = await database.get_name_of_court_ids(valid_ids)

    try:
        court_info_map = {
            court_info["court_id"]: court_info for court_info in court_infos
        }

        for invalid_id in invalid_ids:
            court_info_map[invalid_id] = {
                "court_id": invalid_id,
                "name": "INVALID COURT_ID",
            }

        return court_info_map

    except Exception as e:
        utils.raise_exception(e=e)


########################
#      Add Player      #
########################
async def add_player_to_tournament_db(
    activity_record_id: str, player_ids: List[List[str]]
):  # sourcery skip: for-append-to-extend, simplify-generator, use-named-expression
    """Locks a spot for a player or a team.

    Args:
        activity_records_id: str
        player_ids: List[List[str]]
    """

    try:
        # Get Activity Record
        activity_record = await database.get_activity_record_players_count(
            activity_record_id=activity_record_id
        )
        assert activity_record is not None, "Could not find activity_record."

        # Get Activity Details
        activity_booking = await database.get_tournament_details_for_notif_db(
            activity_id=activity_record.get("activity_id", "")
        )
        assert activity_booking is not None, "Could not find tournament details."

        # Check if tournament has already started or passed
        assert (
            activity_record.get("end_datetime", 0)
            > await utils.current_utc_timestamp_in_milliseconds()
        ), "Tournament has passed."

        # Check if tournament is full
        assert (
            len(activity_record.get("players", [])) < activity_booking["no_of_players"]
        ), "Tournament is full."

        # Check if new players + current players is greater than tournament no of players
        assert (
            len(player_ids) + len(activity_record.get("players", []))
            <= activity_booking["no_of_players"]
        ), f"Added players({len(player_ids)}) + current players({len(activity_record.get('players', []))}) is greater than tournament no of players({activity_booking['no_of_players']})."

        is_team = activity_booking["tournament_type"].startswith("Team")

        # Check if tournament type and player_ids structure is correct
        for item in player_ids:
            if is_team:
                assert (
                    len(item) == 2
                ), "Add 2 players in inner list for Team Americano. No more, no less."
            else:
                assert (
                    len(item) == 1
                ), "Add 1 player in inner list for Americano. No more, no less."

        # Check if player_ids already exists in activity_record
        flatten_player_ids = list(map(str, chain.from_iterable(player_ids)))

        # Remove previous activity_joins documents
        _ = await database.update_to_remove_activity_joins(
            activity_record_id, flatten_player_ids
        )

        flatten_activity_record_players = (
            list(map(str, chain.from_iterable(activity_record["players"])))
            if is_team
            else activity_record["players"]
        )
        for p_id in flatten_player_ids:
            assert p_id not in flatten_activity_record_players, "Player already exists."

        # Check if player_ids are valid !!!!!!!!!!
        player_firebase_ids = flatten_activity_record_players + flatten_player_ids

        # Get all player info of this tournament
        player_infos = await database.get_players_info_for_notification(
            player_ids=player_firebase_ids
        )
        assert player_infos is not None, "Could not find player infos."

        # Get flatten_player_ids list of dicts
        chat_player_ids_list_of_dicts = []
        for p_dict in player_infos:
            chat_player_ids_list_of_dicts.append(
                {
                    "userId": p_dict["userId"],
                    "name": p_dict["name"],
                    "image": p_dict["imageUrl"],
                },
            )

        # Add players to activity_joins
        participant = []
        join_documents_to_insert = []
        for item in player_ids:
            participant.append(list(item) if is_team else item[0])
            join_documents_to_insert.append(
                {
                    "club_id": activity_record["club_id"],
                    "activity_record_id": activity_record_id,
                    "activity_id": activity_record["activity_id"],
                    "activity": "Tournament",
                    "player_ids": [participant[-1]] if not is_team else participant[-1],
                    "team": is_team,
                    "game_lead": None,
                    "position": None,
                    "payment_method": activity_booking.get("payment"),
                    "payment_status": "PENDING",
                    "amount": activity_booking.get("payment_per_person"),
                    "join_request": "ACCEPTED",
                    "waiting": False,
                    "invited": False,
                    "removed": False,
                    "payment_info": [],
                    "description": "Added by club.",
                }
            )

        # Add players to activity_record
        update_act_rec = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].update_one(
            {"_id": ObjectId(activity_record_id)},
            {"$push": {"players": {"$each": participant}}},
        )
        assert (
            update_act_rec.modified_count > 0
        ), "Players not added to activity_record."

        # Add players to activity_joins
        created_act_join = await database.insert_players_to_activity_joins_db(
            join_documents_to_insert
        )

        assert len(created_act_join.inserted_ids) == len(
            join_documents_to_insert
        ), "Players not added to activity_joins."

        # Update tournament matchmaking
        await internal.tournament_matchmaking_helper(activity_record_id, True)

        # Add player to chat channel
        await database.update_chatchannel_player_infos_db(
            activity_record_id, chat_player_ids_list_of_dicts
        )

        # Check expire_at
        await expire_at_check(activity_record_id)

        # NOTIFICATION SECTION
        # Send notification to added players
        send_notif_to_added_players = []

        # Get club info
        club_info = await database.get_club_name_photo_db(
            club_id=activity_record["club_id"]
        )

        # Notification settings
        player_infos = await internal.notification_filter(
            activity_record["club_id"],
            club_info["timezone"],
            player_infos,
            "",
        )
        if player_infos == []:
            return {"players": participant, "message": "Players added successfully."}

        for player_info in player_infos:
            if player_info["firebaseUID"] in flatten_player_ids:
                player_info["title"] = club_info["name"]
                player_info[
                    "body"
                ] = f"You have been added to the {activity_booking.get('activity', '')}"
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

                send_notif_to_added_players.append(player_info)

        # Send notification to all players if tournament is full
        send_notif_to_all_players_if_full = []

        current_num_players = (
            len(player_firebase_ids) // 2 if is_team else len(player_firebase_ids)
        )

        # If tournament is full, send notification to all players
        if (
            current_num_players == activity_booking["no_of_players"]
            and len(player_infos) > 0
        ):
            # Send notification to all players
            for player_info in player_infos:
                player_info["title"] = club_info["name"]
                translate_activity_full = {
                    "activity_type": activity_record.get("activity_type"),
                    "lang": player_info.get("lang", "en"),
                    "translation_type": "ACTIVITY_FULL",
                }
                translate_activity_full = schemas.TranslationDict(
                    **translate_activity_full
                ).dict()
                player_info["body"] = utils.translator.translate(
                    translate_activity_full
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

                send_notif_to_all_players_if_full.append(player_info)

        await database.create_send_same_notifications_to_players(
            notifications_list=send_notif_to_added_players
            + send_notif_to_all_players_if_full
        )

        return {"players": participant, "message": "Players added successfully."}

    except Exception as e:
        utils.raise_exception(e=e)


async def invite_player_to_tournament(activity_record_id, player_ids: List[List[str]]):
    """Invite a player to a tournament.

    Args:
        activity_records_id: str
        player_id: str

    Returns:
        Pymongo insert_one result object.
    """

    try:
        # Get Activity Record
        activity_record = await database.get_activity_record_players_count(
            activity_record_id=activity_record_id
        )
        assert activity_record is not None, "Could not find activity_record."

        activity_type = activity_record["activity_type"]

        # Get Activity Details
        activity_booking = None
        if activity_type == "Tournament":
            activity_booking = await database.get_tournament_details_for_notif_db(
                activity_id=activity_record.get("activity_id", "")
            )
        elif activity_type == "Training":
            activity_booking = await database.get_training_details_for_notif_db(
                activity_id=activity_record.get("activity_id", "")
            )

        assert activity_booking, "Could not find activity details."

        is_team = str(activity_booking.get("tournament_type", "")).startswith("Team")

        # Check if tournament type and player_ids structure is correct
        for item in player_ids:
            if is_team:
                assert (
                    len(item) == 2
                ), "Add 2 player_ids in inner list for Team Americano."
            else:
                assert len(item) == 1, "Add 1 olayer_id in inner list for Activity."

        # activity_joins_list = [
        #     {
        #         "club_id": activity_record.get("club_id"),
        #         "activity_record_id": activity_record_id,
        #         "activity_id": activity_record.get("activity_id"),
        #         "activity": activity_record.get("activity"),
        #         "player_ids": player_id,
        #         "team": is_team,
        #         "game_lead": None,
        #         "position": None,
        #         "payment_method": activity_booking.get("payment"),
        #         "payment_status": "PENDING",
        #         "amount": activity_booking.get("payment_per_person"),
        #         "join_request": "PENDING",
        #         "waiting": False,
        #         "invited": True,
        #         "removed": False,
        #     }
        #     for player_id in player_ids
        # ]
        # inserted_act_joins = await database.insert_players_to_activity_joins_db(
        #     activity_joins_list
        # )

        # NOTIFICATION SECTION
        # Flatten player_ids
        flatten_player_ids = list(map(str, chain.from_iterable(player_ids)))

        # Get all player info of this tournament
        player_infos = await database.get_players_info_for_notification(
            player_ids=flatten_player_ids
        )

        assert player_infos, "Could not find player infos."
        club_info = await database.get_club_name_photo_db(activity_record["club_id"])
        assert club_info, "Could not find club info."

        # Notification settings
        player_infos = await internal.notification_filter(
            activity_record["club_id"],
            club_info["timezone"],
            player_infos,
            "invitations",
        )
        if player_infos == []:
            return True

        # Send notification to all players
        for player_info in player_infos:
            player_info["title"] = f"{club_info['name']}"
            translate_invite_player = {
                "club_name": club_info["name"],
                "activity_type": activity_record.get("activity_type"),
                "lang": player_info.get("lang", "en"),
                "translation_type": "INVITE_PLAYER",
            }
            translate_invite_player = schemas.TranslationDict(
                **translate_invite_player
            ).dict()
            player_info["body"] = utils.translator.translate(translate_invite_player)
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
            notifications_list=player_infos
        )

        return True

    except Exception as e:
        utils.raise_exception(e=e)


async def add_players_to_book_court_db(
    activity_record_id: str,
    player_ids: List[List[str]],
    recurring: Optional[bool] = False,
    user=None,
):
    """Add players to a book court activity.

    Args:
        activity_records_id: str
        player_ids: List[List[str]]
    """
    # add them to all the future book courts
    # after removing a player from recurrents one activity record club will not be able to add players--
    # --in the future activity records until he removes players from all the future activity records

    try:
        # Get Activity Record
        activity_record = await database.get_activity_record_info(
            activity_record_id=activity_record_id, activity_type="Book Court"
        )
        assert activity_record, "Could not find activity_record."

        # Check if Activity Record has already started or passed
        # assert (
        #    activity_record.get("end_datetime", 0)
        #    > await utils.current_utc_timestamp_in_milliseconds()
        # ), "Activity has passed."

        if recurring:
            recurrent_activity_records = await database.get_recurrent_activity_records(
                activity_id=activity_record.get("activity_id", ""),
                start_datetime=activity_record.get("start_datetime"),
                recurrent_id=activity_record.get("recurrent_id", ""),
            )
        else:
            recurrent_activity_records = [activity_record]

        assert recurrent_activity_records, "Could not find recurrent_activity_records."

        # Check if players already exists in activity_record
        # for rec_act_rec in recurrent_activity_records:
        #     assert len(rec_act_rec.get("players", [])) == 0, "Players already exists."

        activity_booking = await database.get_booking_details_for_notif_db(
            activity_id=activity_record.get("activity_id", "")
        )
        assert activity_booking, "Could not find activity details."

        # Get all player info for notification
        participant = []
        if len(player_ids) > 1:
            for item in player_ids:
                participant.append(item[0])
        else:
            participant = player_ids[0]

        player_infos = await database.get_players_info_for_notification(
            player_ids=participant
        )
        assert player_infos, "Could not find player infos."

        # Add players to activity_joins
        join_documents_to_insert: List[Dict[str, Any]] = []
        join_documents_to_insert.extend(
            [
                {
                    "club_id": activity_record["club_id"],
                    "activity_record_id": str(rec_act_rec.get("_id")),
                    "activity_id": rec_act_rec["activity_id"],
                    "activity": "Book Court",
                    "player_ids": participant,
                    "team": False,
                    "game_lead": None,
                    "position": None,
                    "payment_method": "PAY LATER",
                    "payment_status": "PENDING",
                    "amount": activity_booking.get("total_price"),
                    "join_request": "ACCEPTED",
                    "waiting": False,
                    "invited": False,
                    "removed": False,
                    "fully_paid": False,
                    "payment_info": [],
                    "description": "Added by club.",
                }
                for rec_act_rec in recurrent_activity_records
            ]
        )

        # Add players to activity_record
        update_act_rec = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].update_many(
            {
                "_id": {
                    "$in": [
                        rec_act_rec.get("_id")
                        for rec_act_rec in recurrent_activity_records
                    ]
                }
            },
            {
                "$push": {"players": {"$each": participant}},
            },
        )
        assert update_act_rec.modified_count == len(
            recurrent_activity_records
        ), "Players not added to activity_record."

        for activity_join in join_documents_to_insert:
            impacted_player_list = []
            player_id_joins = activity_join["player_ids"]
            activity_join_info = await database.insert_one_players_to_activity_joins_db(
                activity_join
            )
            for player_id in player_id_joins:
                if isinstance(player_id, list):
                    player_id_str = player_id[0]
                else:
                    player_id_str = player_id
                player_info = await database.get_user_info_for_event_db(
                    user_id=player_id_str, user_type="PLAYER"
                )
                player_info["activity_join_id"] = str(activity_join_info.inserted_id)
                impacted_player_list.append(player_info)
            try:
                await internal.create_event_logs_from_activity_record_id(
                    club_id=activity_record["club_id"],
                    event_type="PLAYER_ADD",
                    source_title="player add to activity",
                    activity_record_id=activity_record_id,
                    source_type=activity_record.get("activity_type"),
                    source_sub_type="player booking",
                    logged_in_user=user,
                    update_detail=None,
                    description="player add to activity",
                    impacted_users_detail=impacted_player_list,
                )
            except Exception as e:
                raise_non_http_exception(e=e)

        # Get creator info
        club_info = await database.get_club_name_photo_db(
            club_id=activity_record["club_id"]
        )

        player_notif_list = []

        # Notification settings
        player_infos = await internal.notification_filter(
            activity_record["club_id"],
            club_info["timezone"],
            player_infos,
            "",
        )
        if player_infos == []:
            return {"players": participant, "message": "Players added successfully."}

        # Send notification to all players
        for rec_act_rec in recurrent_activity_records:
            translate_booked_court_player = {
                "club_name": club_info["name"],
                "activity_type": activity_record.get("activity_type"),
                "lang": player_infos[0].get("lang"),
                "translation_type": "ADD_PLAYER_BOOK_COURT",
            }
            translate_booked_court_player = schemas.TranslationDict(
                **translate_booked_court_player
            ).dict()

            player_notif_list.append(
                {
                    "userId": player_infos[0].get("userId"),
                    "firebaseUID": player_infos[0].get("firebaseUID"),
                    "name": player_infos[0].get("name"),
                    "fcmToken": player_infos[0].get("fcmToken"),
                    "email": player_infos[0]["email"],
                    "imageUrl": club_info["photo_url"],
                    "title": club_info["name"],
                    "body": utils.translator.translate(translate_booked_court_player),
                    "payload": {
                        "id": str(rec_act_rec.get("_id")),
                        "type": "booking",
                        "matchType": "booking",
                        "email": club_info["email"],
                        "profileType": "club",
                        "club_id": activity_record["club_id"],
                    },
                }
            )

        await database.create_send_same_notifications_to_players(
            notifications_list=player_notif_list
        )

        return {"players": participant, "message": "Players added successfully."}

    except Exception as e:
        utils.raise_exception(e=e)


############################
#      Notifications       #
############################
async def send_notification_tournament_db(
    activity_record_id: str, club_id: str, extra_notification: bool
):
    try:
        # Get Activity Record
        activity_record = await database.get_activity_record_info_db(
            activity_record_id=activity_record_id
        )
        assert activity_record is not None, "Could not find activity_record."
        assert (
            activity_record.get("end_datetime") >= time.time() * 1000
        ), "Cannot send notification for past activities."
        assert (
            len(activity_record.get("notification_list", [])) < 2
        ), "Maximum number of notifications sent for this tournament."

        notification_list = activity_record.get("notification_list", [])
        if extra_notification:
            notification_list.append("SEND_EXTRA_NOTIFICATION-TOURNAMENT")
        else:
            notification_list.append("SEND_NOTIFICATION-TOURNAMENT")

        mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
            {"_id": ObjectId(activity_record_id)},
            {"$set": {"notification_list": notification_list}},
        )

        return "Notifications will reach players within the next 10 minutes."

    except Exception as e:
        utils.raise_exception(e=e)


async def send_notification_calender_db(
    club_id: str,
    activity_type: str,
    start_datetime: int,
    end_datetime: int,
):
    try:
        assert (
            time.time() * 1000 < end_datetime
        ), "You cannot send notifications for activities of previous month(s)."
        assert (
            time.time() * 1000 + 2629746000 > start_datetime
        ), "You cannot send notifications for activities more than 1 month in the future."
        activity_type_lower = activity_type.lower()
        # club_notification
        club_notification_info = mongodb_client[DBInfo.database][
            CollInfo.clubs
        ].find_one(
            {"_id": club_id},
            {f"notification_info.{activity_type_lower}": 1, "timezone": 1},
        )
        assert club_notification_info is not None, "Could not find club."
        if "notification_info" not in club_notification_info:
            club_notification_info["notification_info"] = {}

        if activity_type_lower not in club_notification_info["notification_info"]:
            club_notification_info["notification_info"][activity_type_lower] = {}

        utc_datetime = datetime.datetime.fromtimestamp(
            (start_datetime + end_datetime) / 2000
        )
        localized_datetime = utc_datetime.astimezone(
            pytz.timezone(club_notification_info["timezone"])
        )
        formatted_datetime = localized_datetime.strftime("%b")

        month = formatted_datetime.upper()
        if (
            month
            not in club_notification_info["notification_info"][activity_type_lower]
        ):
            club_notification_info["notification_info"][activity_type_lower][month] = []
        if (
            len(
                club_notification_info.get("notification_info")
                .get(activity_type_lower)
                .get(month, [])
            )
            == MAX_NOTIFICATIONS_MONTH[activity_type]
        ):
            assert False, "Maximum number of notifications sent for this month."
        else:
            club_notification_info["notification_info"][activity_type_lower][
                month
            ].append("NOTIFY_ALL_FOLLOWERS")
            if (
                len(
                    club_notification_info["notification_info"][
                        activity_type_lower
                    ].keys()
                )
                > 2
            ):
                oldest_record = list(
                    club_notification_info["notification_info"][
                        activity_type_lower
                    ].keys()
                )[0]
                del club_notification_info["notification_info"][activity_type_lower][
                    oldest_record
                ]

        mongodb_client[DBInfo.database][CollInfo.clubs].update_one(
            {"_id": club_id},
            {
                "$set": {
                    f"notification_info.{activity_type_lower}": club_notification_info[
                        "notification_info"
                    ][activity_type_lower]
                }
            },
        )
        return "Notifications will reach players within the next 10 minutes."
    except Exception as e:
        utils.raise_exception(e=e)


async def get_tournament_notification_info_db(activity_record_id: str):
    try:
        notification_list = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].find_one(
            {"_id": ObjectId(activity_record_id)},
            {"notification_list": 1},
        )
        assert notification_list is not None, "No record found."
        return {
            "activity_record_id": activity_record_id,
            "notification_remaining": len(
                notification_list.get("notification_list", [])
            ),
        }
    except Exception as e:
        utils.raise_exception(e=e)


async def get_calender_notification_info_db(
    club_id: str, start_datetime: int, end_datetime: int
):
    """Get the number of notifications sent for a particular month.

    Args:
        club_id: str
        start_datetime: int
        end_datetime: int

    Returns:
        message Dict[str, int]: A map of activity type and the number of notifications sent for that activity type.
    """

    try:
        assert (
            time.time() * 1000 < end_datetime
        ), "No notification information found for activities of previous month(s)."
        assert (
            time.time() * 1000 + 2629746000 > start_datetime
        ), "No notification information found for activities 2 or more months in the future."

        club_notification_info = mongodb_client[DBInfo.database][
            CollInfo.clubs
        ].find_one({"_id": club_id}, {"notification_info": 1, "timezone": 1})
        assert club_notification_info is not None, "Could not find club."

        if "notification_info" not in club_notification_info:
            club_notification_info["notification_info"] = {}

        for activity_type in ["match", "training"]:
            if activity_type not in club_notification_info["notification_info"]:
                club_notification_info["notification_info"][activity_type] = {}

        utc_datetime = datetime.datetime.fromtimestamp(
            (start_datetime + end_datetime) / 2000
        )
        localized_datetime = utc_datetime.astimezone(
            pytz.timezone(club_notification_info["timezone"])
        )
        formatted_datetime = localized_datetime.strftime("%b")

        month = formatted_datetime.upper()
        return {
            "Match": MAX_NOTIFICATIONS_MONTH["Match"]
            - len(club_notification_info["notification_info"]["match"].get(month, [])),
            "Training": MAX_NOTIFICATIONS_MONTH["Training"]
            - len(
                club_notification_info["notification_info"]["training"].get(month, [])
            ),
        }
    except Exception as e:
        utils.raise_exception(e=e)


async def create_booking_for_league(
    book_court_time: Optional[schemas.BookedCourtsTimes],
    season_start_date: str,
    season_end_date: str,
    category,
    club_id,
    level=None,
    sub_level=None,
    division_id=None,
    season_id=None,
    session=None,
    league_name=None,
    division_name=None,
    user=None,
):
    try:
        timezone_name = await internal.get_club_timezone(club_id)
        if not timezone_name:
            timezone_name = "UTC"
        court_id = book_court_time.courtId if book_court_time else ""
        weekday = book_court_time.weekday if book_court_time else []
        weekday_slots = book_court_time.weekdaySlots if book_court_time else []
        if division_name:
            title = f"League game : {league_name}, {division_name}"
        else:
            title = f"Extra time slots: {league_name}"

        for weekday_slot in weekday_slots:
            booking_start_time = weekday_slot.startTime
            booking_end_time = weekday_slot.endTime
            if booking_end_time == "00:00":
                booking_end_time = "24:00"
            (
                start_milliseconds,
                end_milliseconds,
                season_end_milliseconds,
                repeated_days,
            ) = find_weekday_time_occurrences(
                weekdays=weekday,
                target_start_time=booking_start_time,
                target_end_time=booking_end_time,
                start_date=season_start_date,
                end_date=season_end_date,
                timezone_name=timezone_name,
            )
            book_court = schemas.BookCourt(
                activity="Book Court",
                category=category,
                total_price=0,
                discount=0,
                code="",
                info="booking for series league",
                court_ids=[court_id],
                start_datetime=start_milliseconds,
                stop_datetime=end_milliseconds,
                creator_type="clubs",
                created_by=club_id,
                managed_by=club_id,
                title=title,
                recurrent=schemas.Recurrent(
                    status=True,
                    end_datetime=season_end_milliseconds,
                    repeat_every=1,
                    repeat_days=repeated_days,
                ),
            )
            if level is not None:
                book_court.level = level
            if sub_level is not None:
                book_court.sub_level = sub_level
            if division_id is not None:
                book_court.divisionId = division_id
            if season_id is not None:
                book_court.seasonId = season_id

            booking = await internal.create_booking_db(
                club_id, user, book_court, session
            )

            if booking["overlap"]:
                return False
        return True
    except Exception as e:
        utils.raise_exception(e=e)


async def remove_bookings_for_series_division(division_id: str, session):
    try:
        club_bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                {"divisionId": division_id}
            )
        )
        activity_ids = [str(booking.get("_id")) for booking in club_bookings]

        mongodb_client[DBInfo.database][CollInfo.bookings].delete_many(
            {"divisionId": division_id}, session=session
        )

        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_many(
            {"activity_id": {"$in": [activity_ids]}}, session=session
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def remove_divisions_bookings(
    division_ids: List[str], session: Optional[ClientSession] = None
):
    try:
        club_bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                {"divisionId": {"$in": division_ids}}, {"_id": 1}, session=session
            )
        )
        activity_ids = [str(booking.get("_id")) for booking in club_bookings]

        mongodb_client[DBInfo.database][CollInfo.bookings].delete_many(
            {"divisionId": {"$in": division_ids}}, session=session
        )

        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_many(
            {"activity_id": {"$in": activity_ids}}, session=session
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_activity_records_for_division(division_id: str, session=None):
    try:
        club_bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                {"divisionId": division_id}, session=session
            )
        )
        activity_ids = [str(booking.get("_id")) for booking in club_bookings]
        club_activity_records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records]
            .find({"activity_id": {"$in": activity_ids}}, session=session)
            .sort("start_datetime", 1)
        )
        return club_activity_records
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_activity_records_for_division_and_season(
    season_ids: List[str], division_ids: List[str], session=None
):
    try:
        query = {
            "$or": [
                {"seasonId": {"$in": season_ids}},
                {"divisionId": {"$in": division_ids}},
            ]
        }
        club_bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                query, session=session
            )
        )

        activity_ids = [str(booking.get("_id")) for booking in club_bookings]

        activity_records_query = {"activity_id": {"$in": activity_ids}}

        # Retrieve club_activity_records based on the modified query
        club_activity_records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                activity_records_query, session=session
            )
        )
        return club_activity_records

    except Exception as e:
        utils.raise_exception(e=e)


async def player_check_tournament_training(activity_record, player_ids):
    # Get Activity Details
    if activity_record.get("activity_type") == "Tournament":
        activity_booking = await database.get_tournament_details_for_notif_db(
            activity_id=activity_record.get("activity_id", "")
        )
    else:
        activity_booking = await database.get_training_details_for_notif_db(
            activity_id=activity_record.get("activity_id", "")
        )

    assert (
        activity_booking is not None
    ), f"Could not find {activity_record.get('activity_type','').lower()} details."

    # Check if tournament or tranning has already started or passed
    assert (
        activity_record.get("end_datetime", 0)
        > await utils.current_utc_timestamp_in_milliseconds()
    ), f"{activity_record.get('activity_type')} has passed."

    # Check if tournament is full
    assert (
        len(activity_record.get("players", [])) < activity_booking["no_of_players"]
    ), f"{activity_record.get('activity_type')} is full."

    # Check if new players + current players is greater than tournament no of players
    assert (
        len(player_ids) + len(activity_record.get("players", []))
        <= activity_booking["no_of_players"]
    ), f"Added players({len(player_ids)}) + current players({len(activity_record.get('players', []))}) is greater than {activity_record.get('activity_type','').lower()} no of players({activity_booking['no_of_players']})."

    is_team = activity_booking.get("tournament_type", "").startswith("Team")

    if activity_record.get("activity_type") == "Tournament":
        # Check if tournament type and player_ids structure is correct
        for item in player_ids:
            if is_team:
                assert (
                    len(item) == 2
                ), "Add 2 players in inner list for Team Americano. No more, no less."
            else:
                assert (
                    len(item) == 1
                ), "Add 1 player in inner list for Americano. No more, no less."

    return {"is_team": is_team, "activity_booking": activity_booking}


async def player_check_match(activity_record, player_ids):
    # Get Activity Details
    activity_booking = await database.get_match_details_db(
        activity_id=activity_record.get("activity_id", "")
    )
    assert activity_booking is not None, "Could not find macth details."

    # Check if tournament or tranning has already started or passed
    assert (
        activity_record.get("end_datetime", 0)
        > await utils.current_utc_timestamp_in_milliseconds()
    ), "Match has passed."

    # Check if match is full
    assert len(activity_record.get("players", [])) < 4, "Match is full."

    # Check if new players + current players is greater than match no of players
    assert (
        len(player_ids) + len(activity_record.get("players", [])) <= 4
    ), f"Added players({len(player_ids)}) + current players({len(activity_record.get('players', []))}) is greater than 4."

    activity_booking["no_of_players"] = len(player_ids) + len(
        activity_record.get("players", [])
    )
    return activity_booking


async def match_activity_type_to_discount_activity_type(activity_type: str):
    activity_type_mapping = {
        "Book Court": "booking",
        "Match": "matches",
        "Tournament": "tournaments",
        "Training": "training",
    }
    return activity_type_mapping.get(activity_type, None)


####################################
#      Add Player to activity      #
####################################
async def add_player_to_activity_db(
    activity_record_id: str,
    player_ids: List[List[str]],
    club_id: str,
    recurring: Optional[bool],
    credit_refund_amount: Optional[List],
    user=None,
):
    # sourcery skip: for-append-to-extend, simplify-generator, use-named-expression
    """Add players or a team to an activity.

    Args:
        activity_records_id: str
        player_ids: List[List[str]]
        recurring: bool
        user: user details log in user
    """
    try:
        # Get Activity Record
        activity_record = await database.get_activity_record_players_count(
            activity_record_id=activity_record_id
        )
        assert activity_record, "Could not find activity_record."

        # Get Activity Details
        activity_booking = await database.get_activity_info_db(
            activity_id=activity_record.get("activity_id", ""),
            activity_type=activity_record.get("activity_type"),
        )
        assert activity_booking, "Could not find activity details."

        # Check if activity has already started or passed
        # assert (
        #    activity_record.get("end_datetime", 0)
        #    > await utils.current_utc_timestamp_in_milliseconds()
        # ), "Activity has passed."

        # Check if new players + current players is greater than tournament no of players
        # no_of_players for training and tournament and 4 for book court and matches
        assert len(player_ids) + len(
            activity_record.get("players", [])
        ) <= activity_booking.get(
            "no_of_players", 4
        ), f"Added players({len(player_ids)}) + current players({len(activity_record.get('players', []))}) is greater than no of players ({activity_booking.get('no_of_players', 4)})."

        is_team = activity_booking.get("tournament_type", "").startswith("Team")

        # Check if tournament type and player_ids structure is correct
        for item in player_ids:
            if is_team:
                assert (
                    len(item) == 2
                ), "Add 2 players in inner list for Team Americano. No more, no less."
            else:
                assert (
                    len(item) == 1
                ), "Add 1 player in inner list for Non Team Activity. No more, no less."

        flatten_player_ids = list(map(str, chain.from_iterable(player_ids)))
        flatten_names = list(
            filter(
                lambda item: not is_valid_firebase_id(item),
                flatten_player_ids,
            )
        )
        assert "" not in flatten_names, "Name can't be empty."
        flatten_activity_record_players = (
            list(map(str, chain.from_iterable(activity_record["players"])))
            if is_team
            else activity_record["players"]
        )

        first_player_exists = any(
            [
                not item.startswith("__lock_slot__")
                for item in flatten_activity_record_players
            ]
        )
        if activity_record.get("activity_type") == "Match":
            first_player_id = player_ids[0][0]
            assert first_player_exists or is_valid_firebase_id(
                first_player_id
            ), "The lock slot player is not allowed for the first player"

        # Generate lock slot from names
        existing_nums = [
            int(item[13:16])
            for item in flatten_activity_record_players
            if item.startswith("__lock_slot__")
        ]

        curr_num = len(flatten_activity_record_players)

        flatten_locked_slots: List[str] = []
        # Generate next number
        for name in flatten_names:
            for i in range(curr_num + 1, 0, -1):
                if i not in existing_nums:
                    curr_num += 1
                    existing_nums.append(i)

                    # Generate lock slot
                    flatten_locked_slots.append(
                        f"__lock_slot__{str(i).zfill(3)}__{name}"
                    )
                    break

        assert len(flatten_locked_slots) == len(
            flatten_names
        ), "Could not generate lock slots."

        # Replace names with lock slots if name matches
        for name_list in player_ids:
            for ls in flatten_locked_slots[:]:
                if ls.endswith(name_list[0].strip()):
                    name_list[0] = ls
                    flatten_locked_slots.remove(ls)

                elif is_team and ls.endswith(name_list[1].strip()):
                    name_list[1] = ls
                    flatten_locked_slots.remove(ls)

        # Check if player_ids are valid !!!!!!!!!!
        player_firebase_ids = flatten_activity_record_players + flatten_player_ids

        # Check if player_ids already exists in activity_record
        for p_id in flatten_player_ids:
            assert p_id not in flatten_activity_record_players, "Player already exists."
        # Get all player info of this tournament
        player_infos = await database.get_players_info_for_notification(
            player_ids=player_firebase_ids
        )
        assert player_infos is not None, "Could not find player infos."

        # Remove previous activity_joins documents
        _ = await database.update_to_remove_activity_joins(
            activity_record_id, flatten_player_ids
        )

        # Get flatten_player_ids list of dicts
        chat_player_ids_list_of_dicts = []
        for p_dict in player_infos:
            chat_player_ids_list_of_dicts.append(
                {
                    "userId": p_dict["userId"],
                    "name": p_dict["name"],
                    "image": p_dict["imageUrl"],
                },
            )
        # Add player to multiple booking
        recurrent_activity_records = [activity_record]
        if recurring:
            recurrent_activity_records = await database.get_recurrent_activity_records(
                activity_id=activity_record.get("activity_id", ""),
                start_datetime=activity_record.get("start_datetime"),
                recurrent_id=activity_record.get("recurrent_id", ""),
            )
        if activity_record.get("activity_type") == "Match":
            players_current_position = activity_record.get("players_count")

        # Add players to activity_joins
        join_documents_to_insert = []
        activity_record_ids = []
        refund_dicts = []
        for activity_record in recurrent_activity_records:

            # Add to ClubCancellationPolicyJobs
            for item in credit_refund_amount:  # type: ignore
                refund_dicts.append(
                    schemas.ClubCancellationPolicyJobs(
                        booking_id=activity_record["activity_id"],
                        club_id=activity_record["club_id"],
                        player_id=item.player_id,  # type: ignore
                        credits_to_refund=item.amount,  # type: ignore
                        processed=False,
                    ).dict()
                )

            # Match activity type to discount activity type
            activity_type = await match_activity_type_to_discount_activity_type(
                activity_record["activity_type"]
            )

            # Get Sport type example "PADEL"
            result = await database.courts.get_sport_type_by_club_id(club_id)
            if result:
                sport_type = result["sport_type"]

            # Creat Request body for membership discount
            request_body = {
                "player_ids": flatten_player_ids,
                "club_id": club_id,
                "activity_type": activity_type,
                "sport_type": sport_type,
                "start_datetime": activity_record["start_datetime"],
                "end_datetime": activity_record["end_datetime"],
            }

            # Convert json request body to PlayerMembershipDiscount object
            membership_discount_request = schemas.PlayerMembershipDiscount(
                **request_body
            )
            player_discounts = await internal.get_player_membership_discount_db(
                membership_discount_request
            )
            if (
                activity_record.get("activity_type") == "Book Court"
                and activity_booking.get("category") == "player booking"
            ):
                mongo_ids = await database.get_players_mongo_ids(
                    activity_record.get("players") + flatten_player_ids
                )

                fire_mongo_dict = {
                    item["firebaseUID"]: item["_id"] for item in mongo_ids
                }
                # Testing if there is at least one player
                if len(mongo_ids) >= 1:
                    transaction_doc = await database.get_transaction_info_by_source_id(
                        source_id=activity_record_id,
                        user_mongo_id=fire_mongo_dict[activity_record["players"][0]],
                    )

                    # Prepare players to add to splitpaymenttrackers
                    players_to_add = [
                        {
                            "id": mongo_id,
                            "transactionId": None,
                            "hasPaid": player_discounts.get(fire_id, 0) == 100,
                            "amount": 0,
                            "hasAcceptedInvitation": False,
                            "isInvited": False,
                        }
                        for fire_id, mongo_id in fire_mongo_dict.items()
                        if fire_id
                        not in activity_record[
                            "players"
                        ]  # Add the condition to exclude certain values
                    ]

                    if transaction_doc:
                        # Update players in split payment trackers
                        mongodb_client[DBInfo.database][
                            CollInfo.split_payment_trackers
                        ].update_one(
                            {
                                "transactionId": transaction_doc.get("_id"),
                            },
                            {"$push": {"players": {"$each": players_to_add}}},
                        )

            participant = []
            activity_record_ids.append(activity_record["_id"])
            for item in player_ids:
                participant.append(list(item) if is_team else item[0])
                players = [participant[-1]] if not is_team else participant[-1]

                join_documents_to_insert.append(
                    {
                        "club_id": activity_record["club_id"],
                        "activity_record_id": str(activity_record["_id"]),
                        "activity_id": activity_record["activity_id"],
                        "activity": activity_record.get("activity_type"),
                        "player_ids": players,
                        "team": is_team,
                        "game_lead": None,
                        "position": None,
                        "payment_method": activity_booking.get("payment"),
                        "payment_status": "PAYMENT_SUCCESS"
                        if player_discounts.get(item[0])
                        and player_discounts[item[0]] == 100
                        else "PENDING",
                        "amount": activity_booking.get("payment_per_person")
                        or activity_booking.get("total_price", 0),
                        "join_request": "ACCEPTED",
                        "waiting": False,
                        "invited": False,
                        "removed": False,
                        "fully_paid": False,
                        "payment_info": [],
                        "description": "Added by club.",
                    }
                )

                if activity_record.get("activity_type") == "Match":
                    # players_current_position = activity_record.get('players_count')
                    if players_current_position == 0 or not first_player_exists:
                        # Set the first player ID as the team lead
                        game_lead = True
                        position = 1  # Assuming the first player's position is 1
                        players_current_position = (
                            1  # Increase the players_current_position
                        )
                    elif (
                        players_current_position >= 1 and players_current_position <= 4
                    ):
                        # Check the players_current_position
                        game_lead = False
                        players_current_position += (
                            1  # Increse the players_current_position
                        )
                        position = players_current_position  # Update the position
                    else:
                        raise ValueError(
                            "You can't add more than 4 players in a team for a match."
                        )

                    # Update the join document with game_lead and position
                    join_documents_to_insert[-1]["game_lead"] = game_lead
                    join_documents_to_insert[-1]["position"] = position

        # Refund for all activity records
        if refund_dicts != []:
            # Add players to activity_record
            mongodb_client[DBInfo.database][
                CollInfo.cancellation_policy_jobs
            ].insert_many(refund_dicts)

        # Add players to activity_record
        update_act_rec = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].update_many(
            {"_id": {"$in": activity_record_ids}},
            {
                "$push": {"players": {"$each": participant}},
            },
        )
        assert (
            update_act_rec.modified_count > 0
        ), "Players not added to activity_record."

        for activity_join in join_documents_to_insert:
            impacted_player_list = []
            player_id_joins = activity_join["player_ids"]
            activity_join_info = await database.insert_one_players_to_activity_joins_db(
                activity_join
            )
            for player_id in player_id_joins:
                player_info = await database.get_user_info_for_event_db(
                    user_id=player_id, user_type="PLAYER"
                )
                player_info["activity_join_id"] = str(activity_join_info.inserted_id)
                impacted_player_list.append(player_info)
            try:
                await internal.create_event_logs_from_activity_record_id(
                    club_id=activity_record["club_id"],
                    event_type="PLAYER_ADD",
                    source_title="player add to activity",
                    activity_record_id=activity_record_id,
                    source_type=activity_record.get("activity_type"),
                    source_sub_type="player booking",
                    logged_in_user=user,
                    update_detail=None,
                    description="player add to activity",
                    impacted_users_detail=impacted_player_list,
                )
            except Exception as e:
                raise_non_http_exception(e=e)

        # Add to guest_users
        if flatten_names:
            for item in flatten_names:  # type: ignore
                guest_insert = await database.insert_guest_user_activity(
                    activity_record["club_id"], item, activity_record_id
                )
                if not guest_insert.upserted_id or guest_insert.modified_count == 0:
                    logger.info(
                        "Could not add to guest user to history. Someone with same name already exists."
                    )
        # Update tournament matchmaking
        if activity_record.get("activity_type") == "Tournament":
            await internal.tournament_matchmaking_helper(activity_record_id, True)

        # Add player to chat channel
        await database.update_chatchannel_player_infos_db(
            activity_record_id, chat_player_ids_list_of_dicts
        )

        # Check expire_at
        await expire_at_check(activity_record_id)

        # NOTIFICATION SECTION
        # Send notification to added players
        send_notif_to_added_players = []

        # Get club info
        club_info = await database.get_club_name_photo_db(
            club_id=activity_record["club_id"]
        )

        # Notification settings
        player_infos = await internal.notification_filter(
            activity_record["club_id"],
            club_info["timezone"],
            player_infos,
            "",
        )
        if player_infos == []:
            return {"players": participant, "message": "Players added successfully."}

        for player_info in player_infos:
            if player_info["firebaseUID"] in flatten_player_ids:
                player_info["title"] = club_info["name"]
                player_info[
                    "body"
                ] = f"You have been added to the {activity_booking.get('activity', '')}"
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

                send_notif_to_added_players.append(player_info)

        # Send notification to all players if tournament is full
        send_notif_to_all_players_if_full = []

        current_num_players = (
            len(player_firebase_ids) // 2 if is_team else len(player_firebase_ids)
        )

        # If tournament is full, send notification to all players
        if (
            current_num_players == activity_booking.get("no_of_players", 4)
            and len(player_infos) > 0
        ):
            # Send notification to all players
            for player_info in player_infos:
                player_info["title"] = club_info["name"]
                translate_activity_full = {
                    "activity_type": activity_record.get("activity_type"),
                    "lang": player_info.get("lang", "en"),
                    "translation_type": "ACTIVITY_FULL",
                }
                translate_activity_full = schemas.TranslationDict(
                    **translate_activity_full
                ).dict()
                player_info["body"] = utils.translator.translate(
                    translate_activity_full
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

                send_notif_to_all_players_if_full.append(player_info)

        await database.create_send_same_notifications_to_players(
            notifications_list=send_notif_to_added_players
            + send_notif_to_all_players_if_full
        )

        return {"players": participant, "message": "Players added successfully."}

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_bookings_activity_for_series_division(activity_ids: list, session):
    try:
        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_many(
            {"_id": {"$in": activity_ids}}, session=session
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def delete_booking_by_player(activity_records_id, user, request):
    """
    Cancel a booking initiated by a player, including refund processing if applicable.

    Parameters:
    - activity_records_id (str): The unique identifier for the activity record to be canceled.
    - user (tuple): A tuple containing user information
    - request: The HTTP request object containing headers.

    Returns:
    dict: A dictionary containing the status, success, message, and user-related information after canceling the booking.

    Raises:
    HTTPException: If any error occurs during the cancellation process, an exception with details is raised.

    Note:
    - The function performs several checks, including validating the existence of the activity record and booking information.
    - It checks if the user has the authority to cancel the booking based on the creator type and created by information.
    - If the booking is within 6 hours of the start time or has already started, cancellation is not allowed.
    - Refund processing is handled based on the payment method (currency or credits).
    - The function updates payment statuses, performs a refund if needed, and sends a cancellation email to the player.

    Example Usage:
    response = await cancel_booking_by_player("activity_id123", ("user_id123", {"user_type": "player"}), request)
    """
    activity_record = await internal.get_one_activitydb(id=activity_records_id)

    if activity_record is None:
        utils.raise_exception(
            message=f"Activity Record Not Found with id: {activity_records_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    booking_info = await internal.get_booking_info_db(
        activity_id=activity_record["activity_id"], activity="Book Court", is_club=False
    )

    if booking_info is None:
        utils.raise_exception(
            message=f"Booking Info Not Found for activity_records_id: {activity_records_id} with activity_id:{activity_record['activity_id']} !!!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Checking if creator type is player to restric other players and if creator type is clubs to allow players inside activity record
    if (
        booking_info["creator_type"] == "players"
        and booking_info["created_by"] != user[0]
    ) or (
        booking_info["creator_type"] == "clubs"
        and user[0] not in activity_record.get("players", [])
    ):
        utils.raise_exception(
            message="You CANNOT delete others' booking !!!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    club_info = await database.get_club_name_photo_db(
        club_id=activity_record.get("club_id")
    )
    if booking_info.get("cancellation") and booking_info.get("cancellation").get(
        "cancellation_period"
    ):
        cancellation_period = booking_info.get("cancellation").get(
            "cancellation_period"
        )
    else:
        cancellation_period = (
            club_info.get("default_cancellation_time_booking") or 21600000
        )

    current_time_in_ms = await utils.current_utc_timestamp_in_milliseconds()
    if (activity_record["start_datetime"] - current_time_in_ms) < cancellation_period:
        utils.raise_exception(
            message=f"You CANNOT delete booking within {cancellation_period // 3600000} hours of start time OR after the booking has started !!!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Get user mongodb id
    user_mongo_id = await database.get_player_user_mongodb_id(player_id=user[0])
    if user_mongo_id is None:
        utils.raise_exception(
            message=f"User Not Found with id: {user[0]}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Get the transaction details
    transaction = await database.get_transaction_info_by_source_id(
        source_id=activity_records_id, user_mongo_id=user_mongo_id.get("_id")
    )

    response_dict = {}
    if (
        booking_info.get("total_price") * booking_info.get("discount") / 100
    ) != booking_info.get("total_price") and not booking_info[
        "creator_type"
    ] == "clubs":
        if transaction is None:
            utils.raise_exception(
                message=f"Transaction Not Found for activity_records_id: {activity_records_id} !!!",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        # Call the Node JS Refund API for refund
        try:
            response_dict = (
                await external_endpoint.player_refund_for_cancelling_activity_with_auth(
                    jwt=str(request.headers.get("Authorization")),
                    activity_type="booking",
                    activity_records_id=activity_records_id,
                )
            )

            response_dict["success"] = True

        except Exception as e:
            utils.raise_exception(e=e)

    # Club adds player to booking. Player wants to cancel.
    # Delete the activity record
    if len(activity_record["players"]) > 1 and (
        not transaction or not transaction.get("isForSplit", False)
    ):
        await internal.remove_player_db(
            request=request,
            activity_record_id=str(activity_record.get("_id")),
            player_id=user[0],
            club_id=activity_record.get("club_id"),
            refund=True,
            user=user,
        )
    else:
        await internal.remove_one_activitydb(
            id=activity_records_id,
            jwt=str(request.headers.get("Authorization")),
            user=user,
        )

    # Send email to the player about the cancellation
    if user_mongo_id.get("email"):
        club_name = await database.get_club_id_name_photo_db(
            club_id=activity_record["club_id"]
        )
        if not club_name:
            utils.raise_exception(
                message=f"Club Not Found with id: {activity_record['club_id']}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        cancel_mail = await internal.generate_booking_cancel_mail(
            player_email=user_mongo_id.get("email"),
            club_name=club_name["name"],
            start_datetime=activity_record["start_datetime"],
        )

        _ = await internal.send_mail(mail=cancel_mail)

    # delete the chat channel linked to the activity_record_id
    deleted_chatchannels = mongodb_client[DBInfo.database][
        CollInfo.chatchannels
    ].delete_one({"_id": ObjectId(activity_records_id)})
    logger.info(f"deleted_chatchannels: {deleted_chatchannels.raw_result}")

    # delete the chat memebers linked to the chat channel
    deleted_chatChannelMembers = mongodb_client[DBInfo.database][
        CollInfo.chatChannelMembers
    ].delete_many({"channelId": activity_records_id})
    logger.info(f"deleted_chatChannelMembers: {deleted_chatChannelMembers.raw_result}")
    response: Dict[str, Any] = {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Deleted court booking successfully by: {user[0]}.",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "deleted_activity_records_id": activity_records_id,
            "booking_id": booking_info["_id"],
        },
    }

    if response_dict.get("transactionId", ""):
        response["user"]["transaction_id"] = response_dict.get("transactionId")
        response["user"]["transaction_status"] = (
            "REFUND_SUCCESS" if response_dict.get("success", "") else "REFUND_FAILED"
        )

    return response


async def create_bulk_booking_for_league(
    book_court_time: Optional[schemas.BookedCourtsTimes],
    season_start_date: str,
    season_end_date: str,
    category,
    club_id,
    level=None,
    sub_level=None,
    division_id=None,
    season_id=None,
    league_name=None,
    division_name=None,
    user=None,
    user_details=None,
    qt_info=None,
    qt_courts=[],
):
    try:
        creator_dict = {"CLUB": "clubs", "Staff": "staffs", "Player": "players"}
        timezone_name = await internal.get_club_timezone(club_id)
        if not timezone_name:
            timezone_name = "UTC"
        club_booking_list = []
        club_activity_record_list = []
        event_logs_list = []
        court_id = book_court_time.courtId if book_court_time else ""
        weekday = book_court_time.weekday if book_court_time else []
        weekday_slots = book_court_time.weekdaySlots if book_court_time else []
        if division_name:
            title = f"League game : {league_name}, {division_name}"
        else:
            title = f"Extra time slots: {league_name}"

        for weekday_slot in weekday_slots:
            booking_start_time = weekday_slot.startTime
            booking_end_time = weekday_slot.endTime
            if booking_end_time == "00:00":
                booking_end_time = "24:00"
            (
                start_milliseconds,
                end_milliseconds,
                season_end_milliseconds,
                repeated_days,
            ) = find_weekday_time_occurrences(
                weekdays=weekday,
                target_start_time=booking_start_time,
                target_end_time=booking_end_time,
                start_date=season_start_date,
                end_date=season_end_date,
                timezone_name=timezone_name,
            )
            recurrent_data = schemas.Recurrent(
                status=True,
                end_datetime=season_end_milliseconds,
                repeat_every=1,
                repeat_days=repeated_days,
            )
            rule = await utils.make_rule(recurrent_data, start_milliseconds)
            time_list = await internal.generate_time_list(
                rule,
                end_milliseconds - start_milliseconds,
                timezone_name,
            )
            recurrent_id = str(uuid.uuid4())
            qt_enable = False
            access_code = ""
            if court_id in qt_courts:
                qt_enable = True
                access_code = await external_endpoint.generate_access_code()
                qt_info["access_code"] = access_code

            for booking_start_time, booking_end_time in time_list:
                club_bookings_id = ObjectId()
                club_bookings = {
                    "_id": club_bookings_id,
                    "activity": "Book Court",
                    "category": category,
                    "creator_type": creator_dict.get(user[1]["user_type"], "clubs"),
                    "created_by": club_id,
                    "managed_by": club_id,
                    "title": title,
                    "total_price": 0,
                    "amount": 0.0,
                    "discount": 0,
                    "code": "",
                    "info": "booking for series league",
                    "payment_status": "PENDING",
                    "court_ids": [court_id],
                    "start_datetime": booking_start_time,
                    "stop_datetime": booking_end_time,
                    "recurrent": {
                        "status": True,
                        "rule": rule,
                        "end_datetime": season_end_milliseconds,
                        "repeat_every": 1,
                        "repeat_days": repeated_days,
                    },
                    "recurrent_id": recurrent_id,
                }
                if level is not None:
                    club_bookings["level"] = level
                if sub_level is not None:
                    club_bookings["sub_level"] = sub_level
                if division_id is not None:
                    club_bookings["divisionId"] = division_id
                if season_id is not None:
                    club_bookings["seasonId"] = season_id
                club_activity_record_id = ObjectId()
                club_activity_record = {
                    "_id": club_activity_record_id,
                    "club_id": club_id,
                    "activity_id": str(club_bookings_id),
                    "court_ids": [court_id],
                    "activity_type": "Book Court",
                    "recurrent_id": recurrent_id,
                    "start_datetime": booking_start_time,
                    "end_datetime": booking_end_time,
                    "code": access_code,
                    "expire_at": None,
                    "players": [],
                }
                if qt_enable:
                    club_bookings["code"] = access_code
                    club_bookings["qt_requests"] = 1

                    club_activity_record["qt_requests"] = 1
                    (
                        url,
                        headers,
                        payload,
                        access_code_required,
                    ) = await external_endpoint.qt_post_request_for_league(
                        qt_info,
                        court_id,
                        int(booking_start_time) / 1000,
                        int(booking_end_time) / 1000,
                        club_activity_record_id,
                    )
                    club_bookings["qt_tasks"] = [
                        {
                            "action": "CREATE",
                            "url": url,
                            "headers": headers,
                            "payload": payload,
                        }
                    ]
                    if access_code_required:
                        club_bookings["code"] = access_code
                        club_activity_record["code"] = access_code
                club_booking_list.append(club_bookings)
                club_activity_record_list.append(club_activity_record)

                event_logs_doc = schemas.ClubEventLogsSchema(
                    club_id=club_id,
                    event_type="ACTIVITY_CREATE",
                    source_title=title,
                    source_id=str(club_activity_record_id),
                    source_type="Book Court",
                    source_sub_type=category,
                    user_type=user[1]["user_type"],
                    user_mongo_id=user_details["user_mongo_id"],
                    user_firebase_id=user[0],
                    user_email=user_details.get("user_email", ""),
                    user_phone=user_details.get("user_phone", ""),
                    user_name=user_details.get("user_name", ""),
                    user_photo=user_details.get("user_photo", ""),
                    impacted_users_detail=[],
                    description=title,
                ).dict(by_alias=True)
                event_logs_list.append(event_logs_doc)
        return club_booking_list, club_activity_record_list, event_logs_list
    except Exception as e:
        utils.raise_exception(e=e)
