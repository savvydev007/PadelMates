from typing import Any, Dict, List, Optional

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_trainings_info_dict_for_activity_records(
    activity_ids: List[ObjectId], coach_ids: Optional[List] = None
):
    # sourcery skip: reintroduce-else, swap-if-else-branches, use-named-expression
    """Get trainings info dict for activity records

    Args:
        activity_ids (List[ObjectId]): ObjectIds of activitys

    Returns:
        Dict: trainings info
    """

    try:
        query: Dict[str, Any] = {"_id": {"$in": activity_ids}}
        if coach_ids:
            query["coach_id"] = {"$in": coach_ids}

        trainings_details = list(
            mongodb_client[DBInfo.database][CollInfo.trainings].find(
                query,
                {
                    "_id": 0,
                    "activity_id": {"$toString": "$_id"},
                    "title": 1,
                    "category": "$training_type",
                    "creator_type": 1,
                    "created_by": 1,
                    "no_of_players": 1,
                    "training_type": 1,
                    "coach_id": 1,
                },
            )
        )
        if not trainings_details:
            return {}

        # Convert trainings_details to Dict
        return {trainings["activity_id"]: trainings for trainings in trainings_details}

    except Exception as e:
        utils.raise_exception(e=e)


async def get_training_details_db(activity_id: str):
    """Get training details from database

    Args:
        activity_id (str): activity

    Returns:
        dict: training details
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.trainings].find_one(
            {"_id": ObjectId(activity_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_training_details_for_notif_db(
    activity_id: str,
):
    """Get training details from database

    Args:
        activity_id (str): activity
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.trainings].find_one(
            {"_id": ObjectId(activity_id)},
            {
                "_id": 0,
                "activity": 1,
                "activity_id": {"$toString": "$_id"},
                "no_of_players": 1,
                "payment_per_person": 1,
                "payment": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activities_of_coach_of_club_db(
    coach_id: str,
    start: int,
    end: int,
):
    """Get activity records of a club from database

    Args:
        coach_id (str): coach id
        start (str): start datetime
        end (str): end datetime

    Returns:
        list: list of activity records
    """

    try:
        trainings_details = list(
            mongodb_client[DBInfo.database][CollInfo.trainings].find(
                {
                    "coach_id": coach_id,
                    # "start_datetime": {"$gte": start, "$lt": end},
                    "start_datetime": {"$lt": end},
                    "stop_datetime": {"$gt": start},
                },
                {
                    "_id": 0,
                    "activity_id": {"$toString": "$_id"},
                    "title": 1,
                    "creator_type": 1,
                    "created_by": 1,
                    "no_of_players": 1,
                    "training_type": 1,
                },
            )
        )
        if not trainings_details:
            return {}

        # Convert trainings_details to Dict
        return {trainings["activity_id"]: trainings for trainings in trainings_details}
    except Exception as e:
        utils.raise_exception(e=e)
