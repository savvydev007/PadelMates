from typing import List

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_matches_info_dict_for_activity_records(
    activity_ids: List[ObjectId],
):
    # sourcery skip: reintroduce-else, swap-if-else-branches, use-named-expression
    """Get matches info dict for activity records

    Args:
        activity_ids (List[ObjectId]): ObjectIds of activitys

    Returns:
        Dict: matches info
    """

    try:
        matches_details = list(
            mongodb_client[DBInfo.database][CollInfo.matches].find(
                {"_id": {"$in": activity_ids}},
                {
                    "_id": 0,
                    "activity_id": {"$toString": "$_id"},
                    "title": 1,
                    "category": 1,
                    "creator_type": 1,
                    "created_by": 1,
                    "no_of_players": 1,
                },
            )
        )
        if not matches_details:
            return {}

        # Convert matches_details to Dict
        return {matches["activity_id"]: matches for matches in matches_details}

    except Exception as e:
        utils.raise_exception(e=e)


async def get_match_details_db(activity_id: str):
    """Get match details from database

    Args:
        activity_id (str): activity

    Returns:
        dict: match details
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.matches].find_one(
            {"_id": ObjectId(activity_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_match_details_for_notif_db(
    activity_id: str,
):
    """Get match details from database

    Args:
        activity_id (str): activity
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.matches].find_one(
            {"_id": ObjectId(activity_id)},
            {
                "_id": 0,
                "activity": 1,
                "activity_id": {"$toString": "$_id"},
                "created_by": 1,
                "creator_type": 1,
                "match_type": 1,
                "total_price": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)
