from typing import List

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_tournaments_info_dict_for_activity_records(
    activity_ids: List[ObjectId],
):
    # sourcery skip: reintroduce-else, swap-if-else-branches, use-named-expression
    """Get tournaments info dict for activity records

    Args:
        activity_ids (List[ObjectId]): ObjectIds of activitys

    Returns:
        Dict: tournaments info
    """

    try:
        tournaments_details = list(
            mongodb_client[DBInfo.database][CollInfo.tournaments].find(
                {"_id": {"$in": activity_ids}},
                {
                    "_id": 0,
                    "activity_id": {"$toString": "$_id"},
                    "title": 1,
                    "category": "$tournament_type",
                    "creator_type": 1,
                    "created_by": 1,
                    "no_of_players": 1,
                    "tournament_type": 1,
                },
            )
        )
        if not tournaments_details:
            return {}

        # Convert tournaments_details to Dict
        return {
            tournaments["activity_id"]: tournaments
            for tournaments in tournaments_details
        }

    except Exception as e:
        utils.raise_exception(e=e)


async def get_tournament_details_db(activity_id: str):
    """Get tournament details from database

    Args:
        activity_id (str): activity

    Returns:
        dict: tournament details
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.tournaments].find_one(
            {"_id": ObjectId(activity_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_tournament_details_for_notif_db(
    activity_id: str,
):
    """Get tournament details from database

    Args:
        activity_id (str): activity
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.tournaments].find_one(
            {"_id": ObjectId(activity_id)},
            {
                "_id": 0,
                "activity": 1,
                "activity_id": {"$toString": "$_id"},
                "created_by": 1,
                "no_of_players": 1,
                "tournament_type": 1,
                "payment_per_person": 1,
                "payment": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)
