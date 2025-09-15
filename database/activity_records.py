import copy
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import pymongo
from bson import ObjectId

import utils
from CONSTANTS import ACTIVITY_TYPE, COLLECTION_ACTIVITY_TYPE, CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_activity_records_of_players_db(
    player_id: str, activity_type: ACTIVITY_TYPE
):
    """Get activity records of a player from database

    Args:
        player_id (str): player
        activity_type (ACTIVITY_TYPE): activity type

    Returns:
        list: list of activity records
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "activity_type": activity_type,
                    "players": {"$in": [player_id]},
                },
                {
                    "_id": 0,
                    "activity_record_id": {"$toString": "$_id"},
                    "activity_id": 1,
                    "club_id": 1,
                    "start_datetime": 1,
                    "end_datetime": 1,
                    "court_ids": 1,
                    "player_ids": 1,
                },
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_records_of_club_db(
    club_id: str, start: int, end: int, activity_types: Optional[List[str]] = None
):
    """Get activity records of a club from database

    Args:
        club_id (str): club id
        start (str): start datetime
        end (str): end datetime
        activity_types Optional[List[str]]: activity types

    Returns:
        list: list of activity records
    """

    try:
        query = {
            "club_id": club_id,
            "start_datetime": {"$lt": end},
            "end_datetime": {"$gt": start},
        }
        if activity_types:
            query["activity_type"] = {"$in": activity_types}

        pipeline = [
            {"$match": query},
            {"$unwind": "$court_ids"},
            {"$addFields": {"court_id": {"$toObjectId": "$court_ids"}}},
            {
                "$lookup": {
                    "from": CollInfo.courts,
                    "localField": "court_id",
                    "foreignField": "_id",
                    "as": "court_info",
                }
            },
            {"$unwind": "$court_info"},
            {
                "$group": {
                    "_id": "$_id",
                    "club_id": {"$first": "$club_id"},
                    "activity_id": {"$first": "$activity_id"},
                    "activity_type": {"$first": "$activity_type"},
                    "court_ids": {"$first": "$court_ids"},
                    "start_datetime": {"$first": "$start_datetime"},
                    "end_datetime": {"$first": "$end_datetime"},
                    "expire_at": {"$first": "$expire_at"},
                    "players": {"$first": "$players"},
                    "processed": {"$first": "$processed"},
                    "sport_types": {"$addToSet": "$court_info.sport_type"},
                }
            },
        ]

        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
                pipeline  # type: ignore
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_info_db(activity_record_id: str):
    """Get activity record info from database

    Args:
        activity_record_id (str): activity record id

    Returns:
        dict: activity record info
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"_id": ObjectId(activity_record_id)},
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_to_remove_player(activity_record_id: str):
    """Get activity record to remove player from database

    Args:
        activity_record_id (str): activity record id

    Returns:
        dict: activity record
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {
                "_id": ObjectId(activity_record_id),
                "players": {"$ne": []},
            },
            {
                "_id": 0,
                "activity_id": 1,
                "club_id": 1,
                "start_datetime": 1,
                "end_datetime": 1,
                "activity_type": 1,
                "players": 1,
                "players_type": {"$type": {"$first": "$players"}},
            },
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_players_count(activity_record_id: str):
    """Get activity records players count from database

    Args:
        activity_record_id (str): activity record id

    Returns:
        dict: activity record
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {
                "_id": ObjectId(activity_record_id),
            },
            {
                "activity_id": 1,
                "activity_type": 1,
                "club_id": 1,
                "start_datetime": 1,
                "end_datetime": 1,
                "players": 1,
                "recurrent_id": 1,
                "players_count": {"$size": "$players"},
                "players_type": {"$type": {"$first": "$players"}},
            },
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_info(activity_record_id: str, activity_type: str):
    """Get activity records info from database

    Args:
        activity_record_id (str): activity record id

    Returns:
        dict: activity record
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"_id": ObjectId(activity_record_id), "activity_type": activity_type},
            {
                "activity_id": 1,
                "recurrent_id": 1,
                "activity_type": 1,
                "club_id": 1,
                "start_datetime": 1,
                "end_datetime": 1,
                "players": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_recurrent_activity_records(
    activity_id: str, start_datetime: int, recurrent_id: str
):
    """Get all activity records of a recurrent activity from database

    Args:
        activity_id (str): activity id

    Returns:
        list: list of activity records
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "$or": [
                        {"activity_id": activity_id},
                        {"recurrent_id": recurrent_id},
                    ],
                    "start_datetime": {"$gte": start_datetime},
                },
                {
                    "activity_id": 1,
                    "activity_type": 1,
                    "club_id": 1,
                    "start_datetime": 1,
                    "end_datetime": 1,
                    "players": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_court_player_ids_db(activity_record_id: str):
    """Get players of an activity record from database

    Args:
        activity_record_id (str): activity record id

    Returns:
        dict: activity records' court ids and player ids with type
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"_id": ObjectId(activity_record_id)},
            {
                "_id": 0,
                "court_ids": 1,
                "players": 1,
                "club_id": 1,
                "players_type": {"$type": {"$first": "$players"}},
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_court_ids_db(
    activity_record_id: str,
):
    """Get courts of an activity record from database

    Args:
        activity_record_id (str): activity record id

    Returns:
        dict: activity records' court ids and player ids with type
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"_id": ObjectId(activity_record_id)},
            {
                "_id": 0,
                "court_ids": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_future_activity_records_with_court_id_db(court_id: str):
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
                    "court_ids": {"$in": [court_id]},
                    "end_datetime": {"$gt": int(time.time() * 1000)},
                },
                {"_id": 1},
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_recurrent_activity_records_after_specific_date(
    allowed_activities: list, start_datetime: int, end_datetime: int
):
    """
    Retrieve all recurrent activity records of specified types occurring after a specific date.

    Parameters:
    - allowed_activities: list, a list of activity types for which records will be retrieved.
    - start_datetime: int, the start date and time (in some format) for filtering records.
    - end_datetime: int, the end date and time (in some format) for filtering records.

    Returns:
    - list: A list of dictionaries representing recurrent activity records.
    """

    try:
        # Query MongoDB to retrieve activity records
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "recurrent_id": {"$exists": True},
                    "activity_type": {"$in": allowed_activities},
                    "start_datetime": {"$gte": start_datetime},
                    "end_datetime": {"$lte": end_datetime},
                },
                {
                    "activity_id": 1,
                    "activity_type": 1,
                    "club_id": 1,
                    "start_datetime": 1,
                    "end_datetime": 1,
                    "players": 1,
                    "recurrent_id": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_with_court_and_type(activity_record_id):
    """Get activity record with court and type from database

    Args:
        activity_record_id (str): activity record id

    Returns:
        dict: activity record
    """

    try:
        activity_record_doc = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
                [
                    {"$match": {"_id": ObjectId(activity_record_id)}},
                    {
                        "$project": {
                            "_id": 0,
                            "court_ids": 1,
                            "activity_id": {"$toObjectId": "$activity_id"},
                        }
                    },
                    {
                        "$lookup": {
                            "from": CollInfo.tournaments,
                            "localField": "activity_id",
                            "foreignField": "_id",
                            "as": "result",
                        }
                    },
                    {
                        "$project": {
                            "_id": 0,
                            "court_ids": 1,
                            "tournament_type": {"$first": "$result.tournament_type"},
                        }
                    },
                ]
            )
        )

        return None if not activity_record_doc else activity_record_doc[0]

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_players_db(activity_record_id: str):
    """Get players of an activity record from database

    Args:
        activity_record_id (str): activity record id

    Returns:
        dict: activity records' court ids and player ids with type
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"_id": ObjectId(activity_record_id), "players": {"$nin": [[], None]}},
            {
                "_id": 0,
                "club_id": 1,
                "players": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_record_from_activity_id(activity_id: str):
    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].find_one(
            {"activity_id": activity_id}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_records_for_series_division(division_id: str):
    """Get booking list for the division

    Args:
        division_id (str): division id for series game
    """

    try:
        club_bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                {"divisionId": division_id},
            )
        )

        club_booking_ids = [str(booking.get("_id")) for booking in club_bookings]
        if not club_booking_ids:
            return []
        club_activity_records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {"activity_id": {"$in": club_booking_ids}}
            )
        )
        for activity_record in club_activity_records:
            activity_record["_id"] = str(activity_record["_id"])
        return club_activity_records

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_activity_records(activity_record_ids):
    try:
        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_many(
            {"_id": {"$in": activity_record_ids}}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_records_from_ids(activity_record_ids):
    """
    Retrieve activity records from MongoDB using a list of activity record IDs.

    Args:
        activity_record_ids (List[str]): List of activity record IDs to retrieve.

    Returns:
        List[dict]: List of activity records matching the provided IDs.

    Raises:
        Exception: If there's an error during the MongoDB query, an exception is raised.
    """

    # Convert input activity_record_ids to ObjectId
    activity_record_ids = [
        ObjectId(activity_record_id) for activity_record_id in activity_record_ids
    ]

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {"_id": {"$in": activity_record_ids}}
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def search_activity_of_players(
    club_id: str,
    player_id: List[str],
    interval: str,
    activity_types: List[str],
    limit: int = 0,
    skip: int = 0,
):
    """Search activity of players with firebaseUID

    Args:
        club_id: str
        player_id: str (firebaseUID)
        interval: str [PAST|PRESENT|FUTURE]
        activity_types: str ["Book Court", "Match", "Tournament", "Training"]
        limit: int
        skip: int


    Returns:
        Activities near current time is at the top.
        Dict: {
            start_datetime
            end_datetime
            activity_id
        }
    """

    try:
        current_time = int(time.time() * 1000)
        query = {
            "club_id": club_id,
            "$or": [
                {"players": {"$in": player_id}},
                {"players": {"$elemMatch": {"$elemMatch": {"$in": player_id}}}},
            ],
            "activity_type": {"$in": activity_types},
        }
        sort_criteria = []
        if interval == "PAST":
            query["end_datetime"] = {"$lt": current_time}
            sort_criteria.append(("start_datetime", pymongo.DESCENDING))
        elif interval == "PRESENT":
            query["start_datetime"] = {"$lte": current_time}
            query["end_datetime"] = {"$gte": current_time}
            sort_criteria.append(("start_datetime", pymongo.ASCENDING))
        elif interval == "FUTURE":
            query["start_datetime"] = {"$gt": current_time}
            sort_criteria.append(("start_datetime", pymongo.ASCENDING))

        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records]
            .find(
                query,
                {
                    "_id": 0,
                    "activity_record_id": {"$toString": "$_id"},
                    "activity_type": 1,
                    "activity_id": 1,
                    "start_datetime": 1,
                    "end_datetime": 1,
                },
            )
            .sort(sort_criteria)
            .skip(skip)
            .limit(limit)
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def search_activity_of_guest_players(
    activity_record_ids: List[str],
    interval: str,
    activity_types: List[str],
    limit: int = 0,
    skip: int = 0,
):
    """Search activity of guest players

    Args:
        activity_record_ids: List[str]
        interval: str [PAST|PRESENT|FUTURE]
        activity_types: str ["Book Court", "Match", "Tournament", "Training"]
        page_size: int

    Returns:
        Activities near current time is at the top.
        Dict: {
            start_datetime
            end_datetime
            activity_id
        }
    """

    try:
        current_time = int(time.time() * 1000)
        query: Dict[str, Any] = {
            "_id": {"$in": [ObjectId(item) for item in activity_record_ids]},
            "activity_type": {"$in": activity_types},
        }

        if interval == "PAST":
            query["end_datetime"] = {"$lt": current_time}
        elif interval == "PRESENT":
            query["start_datetime"] = {"$lte": current_time}
            query["end_datetime"] = {"$gte": current_time}
        elif interval == "FUTURE":
            query["start_datetime"] = {"$gt": current_time}

        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records]
            .find(
                query,
                {
                    "_id": 0,
                    "activity_record_id": {"$toString": "$_id"},
                    "activity_id": 1,
                    "activity_type": 1,
                    "start_datetime": 1,
                    "end_datetime": 1,
                },
            )
            .skip(skip)
            .limit(limit)
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_fully_paid_db(activity_record_id: str, fully_paid: bool):
    """Update activity record fully paid field given activity record id"""

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
            {"_id": ObjectId(activity_record_id)}, {"$set": {"fully_paid": fully_paid}}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activities_count_for_anonymous_user_db(
    player_id: str, creator_type: str, upcoming: bool = False
):
    try:
        current_time = int(time.time() * 1000)
        query = {
            "players": {"$in": [player_id]},
        }
        if upcoming:
            query["start_datetime"] = {"$gt": current_time}  # type: ignore

        pipeline = [
            {"$match": query},  # Filter based on the query
            {"$addFields": {"activity_object_id": {"$toObjectId": "$activity_id"}}},
            {
                "$lookup": {
                    "from": CollInfo.tournaments,
                    "localField": "activity_object_id",
                    "foreignField": "_id",
                    "as": "tournaments",
                }
            },
            {
                "$lookup": {
                    "from": CollInfo.trainings,
                    "localField": "activity_object_id",
                    "foreignField": "_id",
                    "as": "trainings",
                }
            },
            {
                "$lookup": {
                    "from": CollInfo.bookings,
                    "localField": "activity_object_id",
                    "foreignField": "_id",
                    "as": "bookings",
                }
            },
            {
                "$lookup": {
                    "from": CollInfo.matches,
                    "localField": "activity_object_id",
                    "foreignField": "_id",
                    "as": "matches",
                }
            },
            {
                "$match": {
                    "$or": [
                        {
                            "$and": [
                                {"activity_type": "Tournament"},
                                {"tournaments.creator_type": creator_type},
                            ]
                        },
                        {
                            "$and": [
                                {"activity_type": "Training"},
                                {"trainings.creator_type": creator_type},
                            ]
                        },
                        {
                            "$and": [
                                {"activity_type": "Book Court"},
                                {"bookings.creator_type": creator_type},
                            ]
                        },
                        {
                            "$and": [
                                {"activity_type": "Match"},
                                {"matches.creator_type": creator_type},
                            ]
                        },
                    ]
                }
            },
            {
                "$group": {"_id": None, "count": {"$sum": 1}}
            },  # Group all documents and count them
        ]
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(pipeline)  # type: ignore
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_tournaments_count_for_anonymous_user_db(
    player_id: str, creator_type: str, upcoming: bool = False
):
    try:
        current_time = int(time.time() * 1000)
        query = {
            "players": {"$in": [player_id]},
        }
        if upcoming:
            query["start_datetime"] = {"$gt": current_time}  # type: ignore

        pipeline = [
            {"$match": query},  # Filter based on the query
            {"$addFields": {"activity_object_id": {"$toObjectId": "$activity_id"}}},
            {
                "$lookup": {
                    "from": CollInfo.tournaments,
                    "localField": "activity_object_id",
                    "foreignField": "_id",
                    "as": "tournaments",
                }
            },
            {"$match": {"tournaments.creator_type": creator_type}},
            # Group all documents and count them
            {"$group": {"_id": None, "count": {"$sum": 1}}},
        ]
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(pipeline)  # type: ignore
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_coach_activities_db(
    club_id: str,
    start: Optional[int] = None,
    end: Optional[int] = None,
    coach_id: Optional[str] = None,
    limit: Optional[int] = 0,
    skip: Optional[int] = 0,
):
    """Get activities with coach details from database"""

    try:
        aggregation_pipeline: List[Dict[str, Any]] = []
        activity_record_filter: Dict[str, Any] = {
            "$match": {"club_id": club_id, "activity_type": "Training"}
        }

        # start and end datetime filter logic
        if start and end:
            activity_record_filter["$match"].update(
                {"start_datetime": {"$lt": end}, "end_datetime": {"$gt": start}}
            )

        elif start and not end:
            activity_record_filter["$match"].update(
                {
                    "$or": [
                        {"start_datetime": {"$gte": start}},
                        {"end_datetime": {"$gte": start}},
                    ]
                }
            )

        elif end and not start:
            activity_record_filter["$match"].update(
                {
                    "$or": [
                        {"start_datetime": {"$lte": end}},
                        {"end_datetime": {"$lte": end}},
                    ]
                }
            )

        aggregation_pipeline.append(activity_record_filter)
        aggregation_pipeline.extend(
            [
                {"$addFields": {"activity_record_id": {"$toString": "$_id"}}},
                {"$addFields": {"acitivity_id_oid": {"$toObjectId": "$activity_id"}}},
            ]
        )
        aggregation_pipeline.append(
            {
                "$lookup": {
                    "from": CollInfo.trainings,
                    "localField": "acitivity_id_oid",
                    "foreignField": "_id",
                    "as": "trainings",
                }
            }
        )
        aggregation_pipeline.append({"$unwind": "$trainings"})
        aggregation_pipeline.append(
            {
                "$addFields": {
                    "coach_id": {
                        "$convert": {
                            "input": "$trainings.coach_id",
                            "to": "objectId",
                            "onError": None,
                        }
                    }
                }
            }
        )
        aggregation_pipeline.append(
            {
                "$lookup": {
                    "from": CollInfo.coaches,
                    "localField": "coach_id",
                    "foreignField": "_id",
                    "as": "coaches",
                }
            }
        )
        aggregation_pipeline.append({"$unwind": "$coaches"})
        if coach_id:
            aggregation_pipeline.append({"$match": {"trainings.coach_id": coach_id}})

        if skip != -1:
            now = datetime.now(timezone.utc)
            start_of_day = (
                int(
                    datetime(
                        now.year, now.month, now.day, 0, 0, 0, tzinfo=timezone.utc
                    ).timestamp()
                )
                * 1000
            )
            end_of_day = (
                int(
                    datetime(
                        now.year, now.month, now.day, 23, 59, 59, tzinfo=timezone.utc
                    ).timestamp()
                )
                * 1000
            )
            aggregation_pipeline.append(
                {
                    "$addFields": {
                        "is_today": {
                            "$cond": {
                                "if": {
                                    "$and": [
                                        {"$gte": ["$start_datetime", start_of_day]},
                                        {"$lt": ["$start_datetime", end_of_day]},
                                    ]
                                },
                                "then": 1,
                                "else": 0,
                            }
                        }
                    }
                }
            )
        # Convert court_ids to ObjectId
        aggregation_pipeline.append(
            {
                "$addFields": {
                    "court_ids": {
                        "$map": {
                            "input": "$court_ids",
                            "as": "id",
                            "in": {"$toObjectId": "$$id"},
                        }
                    }
                }
            }
        )

        aggregation_pipeline.append(
            {
                "$lookup": {
                    "from": CollInfo.courts,
                    "let": {"court_ids": "$court_ids"},
                    "pipeline": [
                        {"$match": {"$expr": {"$in": ["$_id", "$$court_ids"]}}},
                        {"$project": {"sport_type": 1}},
                    ],
                    "as": "courts",
                }
            }
        )

        aggregation_pipeline.append(
            {"$addFields": {"sport_types": "$courts.sport_type"}}
        )

        # Convert court_ids back to string
        aggregation_pipeline.append(
            {
                "$addFields": {
                    "court_ids": {
                        "$map": {
                            "input": "$court_ids",
                            "as": "id",
                            "in": {"$toString": "$$id"},
                        }
                    }
                }
            }
        )
        aggregation_pipeline.append(
            {
                "$project": {
                    "_id": 0,
                    "activity_record_id": 1,
                    "activity_id": 1,
                    "recurrent_id": 1,
                    "activity_title": "$trainings.title",
                    "activity_type": 1,
                    "sport_types": 1,
                    "category": "$trainings.training_type",
                    "start_datetime": 1,
                    "end_datetime": 1,
                    "court_ids": 1,
                    "created_by": "$trainings.created_by",
                    "managed_by": "$trainings.managed_by",
                    "no_of_participants": {"$size": {"$ifNull": ["$players", []]}},
                    "payment_per_person": "$trainings.payment_per_person",
                    "coach_id": "$trainings.coach_id",
                    "coach_name": "$coaches.name",
                    "coach_photo": "$coaches.photo_url",
                    "total_capacity": {"$literal": 1},
                }
            }
        )
        sort_query = {"$sort": {"start_datetime": -1}}
        if skip != -1:
            aggregation_pipeline[-1]["$project"]["is_today"] = 1
            sort_query = {"$sort": {"is_today": -1, "start_datetime": 1}}
        aggregation_pipeline.append(sort_query)

        if skip and skip != -1:
            aggregation_pipeline.append({"$skip": skip})
        if limit:
            aggregation_pipeline.append({"$limit": limit})

        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
                aggregation_pipeline
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_activities_filter_db(
    club_id: str,
    activity_type: str,
    start: Optional[int] = None,
    end: Optional[int] = None,
    coach_id: Optional[str] = None,
    limit: Optional[int] = 0,
    skip: Optional[int] = 0,
):
    """Get activities with coach details from database"""

    try:
        aggregation_pipeline: List[Dict[str, Any]] = []
        activity_record_filter: Dict[str, Any] = {
            "$match": {"club_id": club_id, "activity_type": activity_type}
        }

        # start and end datetime filter logic
        if start and end:
            activity_record_filter["$match"].update(
                {"start_datetime": {"$lt": end}, "end_datetime": {"$gt": start}}
            )

        elif start and not end:
            activity_record_filter["$match"].update(
                {
                    "$or": [
                        {"start_datetime": {"$gte": start}},
                        {"end_datetime": {"$gte": start}},
                    ]
                }
            )

        elif end and not start:
            activity_record_filter["$match"].update(
                {
                    "$or": [
                        {"start_datetime": {"$lte": end}},
                        {"end_datetime": {"$lte": end}},
                    ]
                }
            )

        aggregation_pipeline.append(activity_record_filter)
        aggregation_pipeline.extend(
            [
                {"$addFields": {"activity_record_id": {"$toString": "$_id"}}},
                {"$addFields": {"acitivity_id_oid": {"$toObjectId": "$activity_id"}}},
            ]
        )
        aggregation_pipeline.append(
            {
                "$lookup": {
                    "from": COLLECTION_ACTIVITY_TYPE[activity_type],
                    "localField": "acitivity_id_oid",
                    "foreignField": "_id",
                    "as": "activities",
                }
            }
        )
        aggregation_pipeline.append({"$unwind": "$activities"})

        if skip != -1:
            now = datetime.now(timezone.utc)
            start_of_day = (
                int(
                    datetime(
                        now.year, now.month, now.day, 0, 0, 0, tzinfo=timezone.utc
                    ).timestamp()
                )
                * 1000
            )
            end_of_day = (
                int(
                    datetime(
                        now.year, now.month, now.day, 23, 59, 59, tzinfo=timezone.utc
                    ).timestamp()
                )
                * 1000
            )
            aggregation_pipeline.append(
                {
                    "$addFields": {
                        "is_today": {
                            "$cond": {
                                "if": {
                                    "$and": [
                                        {"$gte": ["$start_datetime", start_of_day]},
                                        {"$lt": ["$start_datetime", end_of_day]},
                                    ]
                                },
                                "then": 1,
                                "else": 0,
                            }
                        }
                    }
                }
            )
        # Convert court_ids to ObjectId
        aggregation_pipeline.append(
            {
                "$addFields": {
                    "court_ids": {
                        "$map": {
                            "input": "$court_ids",
                            "as": "id",
                            "in": {"$toObjectId": "$$id"},
                        }
                    }
                }
            }
        )

        aggregation_pipeline.append(
            {
                "$lookup": {
                    "from": CollInfo.courts,
                    "let": {"court_ids": "$court_ids"},
                    "pipeline": [
                        {"$match": {"$expr": {"$in": ["$_id", "$$court_ids"]}}},
                        {"$project": {"sport_type": 1}},
                    ],
                    "as": "courts",
                }
            }
        )

        aggregation_pipeline.append(
            {"$addFields": {"sport_types": "$courts.sport_type"}}
        )

        # Convert court_ids back to string
        aggregation_pipeline.append(
            {
                "$addFields": {
                    "court_ids": {
                        "$map": {
                            "input": "$court_ids",
                            "as": "id",
                            "in": {"$toString": "$$id"},
                        }
                    }
                }
            }
        )
        aggregation_pipeline.append(
            {
                "$project": {
                    "_id": 0,
                    "activity_record_id": 1,
                    "activity_id": 1,
                    "recurrent_id": 1,
                    "activity_title": "$activities.title",
                    "activity_type": 1,
                    "sport_types": 1,
                    "category": "$activities.training_type",
                    "start_datetime": 1,
                    "end_datetime": 1,
                    "court_ids": 1,
                    "created_by": "$activities.created_by",
                    "managed_by": "$activities.managed_by",
                    "no_of_participants": {"$size": {"$ifNull": ["$players", []]}},
                    "payment_per_person": "$activities.payment_per_person",
                    "coach_id": "$activities.coach_id",
                    "coach_name": "$coaches.name",
                    "coach_photo": "$coaches.photo_url",
                    "total_capacity": {"$literal": 1},
                }
            }
        )
        if activity_type == "Tournament":
            aggregation_pipeline[-1]["$project"][
                "category"
            ] = "$activities.tournament_type"
            aggregation_pipeline[-1]["$project"][
                "payment_per_person"
            ] = "$activities.payment_per_person"
            aggregation_pipeline[-1]["$project"][
                "total_capacity"
            ] = "$activities.no_of_players"
        elif activity_type == "Book Court":
            aggregation_pipeline[-1]["$project"]["category"] = "$activities.category"
            aggregation_pipeline[-1]["$project"][
                "payment_per_person"
            ] = "$activities.total_price"
            aggregation_pipeline[-1]["$project"]["total_capacity"] = {"$literal": 4}
        elif activity_type == "Match":
            aggregation_pipeline[-1]["$project"]["category"] = "$activities.match_type"
            aggregation_pipeline[-1]["$project"][
                "payment_per_person"
            ] = "$activities.payment_per_person"
            aggregation_pipeline[-1]["$project"]["total_capacity"] = {"$literal": 4}
        sort_query = {"$sort": {"start_datetime": -1}}
        if skip != -1:
            aggregation_pipeline[-1]["$project"]["is_today"] = 1
            sort_query = {"$sort": {"is_today": -1, "start_datetime": 1}}
        aggregation_pipeline.append(sort_query)
        if skip and skip != -1:
            aggregation_pipeline.append({"$skip": skip})
        if limit:
            aggregation_pipeline.append({"$limit": limit})

        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
                aggregation_pipeline
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


def update_the_aggregation_pipeline_for_activities_filter(
    aggregation_pipeline: List[Any],
    activity_type,
    coach_id,
    skip,
    limit,
    today_time,
    time_filter,
):
    """Updates the pipeline for filter the actvities with required details and manages to retrive old and upcoming activities"""
    aggregation_pipeline.extend(
        [
            {"$addFields": {"activity_record_id": {"$toString": "$_id"}}},
            {"$addFields": {"acitivity_id_oid": {"$toObjectId": "$activity_id"}}},
        ]
    )
    aggregation_pipeline.append(
        {
            "$lookup": {
                "from": COLLECTION_ACTIVITY_TYPE[activity_type],
                "localField": "acitivity_id_oid",
                "foreignField": "_id",
                "as": "activities",
            }
        }
    )
    aggregation_pipeline.append({"$unwind": "$activities"})

    if activity_type == "Training":
        aggregation_pipeline.append(
            {
                "$addFields": {
                    "coach_id": {
                        "$convert": {
                            "input": "$activities.coach_id",
                            "to": "objectId",
                            "onError": None,
                        }
                    }
                }
            }
        )
        aggregation_pipeline.append(
            {
                "$lookup": {
                    "from": CollInfo.coaches,
                    "localField": "coach_id",
                    "foreignField": "_id",
                    "as": "coaches",
                }
            }
        )
        aggregation_pipeline.append({"$unwind": "$coaches"})
        if coach_id:
            aggregation_pipeline.append({"$match": {"activities.coach_id": coach_id}})

    # Convert court_ids to ObjectId
    aggregation_pipeline.append(
        {
            "$addFields": {
                "court_ids": {
                    "$map": {
                        "input": "$court_ids",
                        "as": "id",
                        "in": {"$toObjectId": "$$id"},
                    }
                }
            }
        }
    )

    aggregation_pipeline.append(
        {
            "$lookup": {
                "from": CollInfo.courts,
                "let": {"court_ids": "$court_ids"},
                "pipeline": [
                    {"$match": {"$expr": {"$in": ["$_id", "$$court_ids"]}}},
                    {"$project": {"name": 1, "sport_type": 1}},
                ],
                "as": "court_details",
            }
        }
    )

    aggregation_pipeline.append(
        {
            "$addFields": {
                "sport_types": {"$setUnion": "$court_details.sport_type"},
                "courts": {
                    "$map": {
                        "input": "$court_details",
                        "as": "court",
                        "in": {
                            "id": {"$toString": "$$court._id"},
                            "name": "$$court.name",
                        },
                    }
                },
            }
        }
    )

    # Convert court_ids back to string
    aggregation_pipeline.append(
        {
            "$addFields": {
                "court_ids": {
                    "$map": {
                        "input": "$court_ids",
                        "as": "id",
                        "in": {"$toString": "$$id"},
                    }
                }
            }
        }
    )
    aggregation_pipeline.append(
        {
            "$project": {
                "_id": 0,
                "activity_record_id": 1,
                "activity_id": 1,
                "recurrent_id": 1,
                "activity_title": "$activities.title",
                "activity_type": 1,
                "court_ids": 1,
                "sport_types": 1,
                "category": "$activities.training_type",
                "start_datetime": 1,
                "end_datetime": 1,
                "created_by": "$activities.created_by",
                "managed_by": "$activities.managed_by",
                "no_of_participants": {"$size": {"$ifNull": ["$players", []]}},
                "payment_per_person": "$activities.payment_per_person",
                "coach_id": "$activities.coach_id",
                "coach_name": "$coaches.name",
                "coach_photo": "$coaches.photo_url",
                "total_capacity": {"$literal": 1},
                "courts": 1,
            }
        }
    )
    if activity_type == "Tournament":
        aggregation_pipeline[-1]["$project"]["category"] = "$activities.tournament_type"
        aggregation_pipeline[-1]["$project"][
            "payment_per_person"
        ] = "$activities.payment_per_person"
        aggregation_pipeline[-1]["$project"][
            "total_capacity"
        ] = "$activities.no_of_players"
    elif activity_type == "Book Court":
        aggregation_pipeline[-1]["$project"]["category"] = "$activities.category"
        aggregation_pipeline[-1]["$project"][
            "payment_per_person"
        ] = "$activities.total_price"
        aggregation_pipeline[-1]["$project"]["total_capacity"] = {"$literal": 4}
    elif activity_type == "Match":
        aggregation_pipeline[-1]["$project"]["category"] = "$activities.match_type"
        aggregation_pipeline[-1]["$project"][
            "payment_per_person"
        ] = "$activities.payment_per_person"
        aggregation_pipeline[-1]["$project"]["total_capacity"] = {"$literal": 4}
    elif activity_type == "Training":
        aggregation_pipeline[-1]["$project"]["total_capacity"] = {"$literal": 1}

    if skip and skip < 0 and not time_filter:
        # Fetch the number of old activities given in the negetive skip value
        old_activities_limit = abs(skip) if abs(skip) < limit else limit
        old_activities_pipeline = copy.deepcopy(aggregation_pipeline)
        old_activities_pipeline[0]["$match"]["start_datetime"] = {"$lt": today_time}
        sort_query = {"$sort": {"start_datetime": -1}}
        old_activities_pipeline.append(sort_query)
        old_activities_pipeline.append({"$limit": old_activities_limit})

        # Fetch the todays' and upcoming activities for the remaining limit
        today_and_upcoming_activities_pipeline = None
        if abs(skip) < limit:
            upcoming_activities_limit = limit - abs(skip)
            today_and_upcoming_activities_pipeline = copy.deepcopy(aggregation_pipeline)
            today_and_upcoming_activities_pipeline[0]["$match"]["start_datetime"] = {
                "$gte": today_time
            }
            sort_query = {"$sort": {"start_datetime": 1}}
            today_and_upcoming_activities_pipeline.append(sort_query)
            today_and_upcoming_activities_pipeline.append(
                {"$limit": upcoming_activities_limit}
            )

        # Returning the pipelines to fetch activties
        return old_activities_pipeline, today_and_upcoming_activities_pipeline

    else:
        if skip and skip > 0:
            aggregation_pipeline.append({"$skip": skip})
        if limit:
            aggregation_pipeline.append({"$limit": limit})
        return None, aggregation_pipeline


async def get_all_activities_filter_v2_db(
    club_id: str,
    activity_type: str,
    start: Optional[int] = None,
    end: Optional[int] = None,
    coach_id: Optional[str] = None,
    limit: Optional[int] = 0,
    skip: Optional[int] = 0,
):
    """Get the filtered activities with the court and coach details"""

    try:
        now = datetime.now(timezone.utc)
        today_time = (
            int(
                datetime(
                    now.year, now.month, now.day, 0, 0, 0, tzinfo=timezone.utc
                ).timestamp()
            )
            * 1000
        )
        aggregation_pipeline: List[Dict[str, Any]] = []
        activity_record_filter: Dict[str, Any] = {
            "$match": {"club_id": club_id, "activity_type": activity_type}
        }
        current_time = await utils.current_utc_timestamp_in_milliseconds()

        # start and end datetime filter logic to get ongoing activities in given period
        if start and end:
            activity_record_filter["$match"].update(
                {
                    "start_datetime": {"$lt": end, "$gt": start},
                    "end_datetime": {"$gt": start},
                }
            )

        elif start and not end:
            activity_record_filter["$match"].update(
                {
                    "$or": [
                        {"start_datetime": {"$gte": start}},
                        {"end_datetime": {"$gte": start}},
                    ]
                }
            )

        elif end and not start:
            activity_record_filter["$match"].update(
                {
                    "$or": [
                        {"start_datetime": {"$lte": end}},
                        {"end_datetime": {"$lte": end}},
                    ]
                }
            )
        elif not start and not end:
            activity_record_filter["$match"].update(
                {"start_datetime": {"$gte": today_time}},
            )

        aggregation_pipeline.append(activity_record_filter)

        upcoming_activities_filter = copy.deepcopy(activity_record_filter)
        upcoming_activities_filter["$match"]["start_datetime"] = {"$gte": current_time}
        upcoming_activities_filter["$match"].pop("end_datetime", None)
        total_upcoming_activites_data = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
                [upcoming_activities_filter, {"$count": "total_upcoming_activities"}]
            )
        )

        total_activites_filter = copy.deepcopy(activity_record_filter)
        if skip and skip < 0 and not (start or end):
            total_activites_filter["$match"]["start_datetime"] = {"$gte": today_time}
        total_activites_filter["$match"].pop("end_datetime", None)
        total_activites_data = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
                [total_activites_filter, {"$count": "total_activities"}]
            )
        )

        (
            old_activities_pipeline,
            today_and_upcoming_activities_pipeline,
        ) = update_the_aggregation_pipeline_for_activities_filter(
            aggregation_pipeline,
            activity_type,
            coach_id,
            skip,
            limit,
            today_time,
            time_filter=(start or end),
        )
        old_activities = []
        if old_activities_pipeline:
            old_activities = list(
                mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
                    old_activities_pipeline
                )
            )
            old_activities.reverse()
        upcoming_activities = []
        if today_and_upcoming_activities_pipeline:
            upcoming_activities = list(
                mongodb_client[DBInfo.database][CollInfo.activity_records].aggregate(
                    today_and_upcoming_activities_pipeline
                )
            )

        total_upcoming_activities = total_upcoming_activites_data[0].get(
            "total_upcoming_activities", 0
        )
        if len(total_activites_data):
            total_activities = total_activites_data[0].get("total_activities", 0) + len(
                old_activities
            )
        else:
            total_activities = 0
        number_of_pages = total_activities // limit if limit else 1
        return {
            "total_upcoming_activities": total_upcoming_activities,
            "total_activities": total_activities,
            "number_of_pages": number_of_pages,
            "activities": old_activities + upcoming_activities,
        }

    except Exception as e:
        utils.raise_exception(e=e)


async def insert_activity_record_list_db(activity_record_list, session=None):
    """Get activity record info from database

    Args:
        activity_record_list: list of activity record
        session: client session

    Returns:
        dict: activity record info
    """

    try:
        mongodb_client[DBInfo.database][CollInfo.activity_records].insert_many(
            activity_record_list, session=session
        )
    except Exception as e:
        utils.raise_exception(e=e)
