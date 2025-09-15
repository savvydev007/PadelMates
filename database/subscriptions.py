from typing import List

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_subscription_info(subscription_id: str):
    """Get subscription name and photo by subscription id.

    Args:
        subscription_id (str): subscription id.

    Returns:
        Dict[str, str]: subscription name and photo.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.subscriptions].find_one(
            {"_id": ObjectId(subscription_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_subscription_info_created_at_dict(subscription_ids: List[str]):
    """Get subscription name and photo by subscription id.

    Args:
        subscription_id (str): subscription id.

    Returns:
        Dict[str, str]: subscription name and photo.
    """

    try:
        sub_info = mongodb_client[DBInfo.database][CollInfo.subscriptions].find(
            {
                "_id": {
                    "$in": [
                        ObjectId(subscription_id)
                        for subscription_id in subscription_ids
                    ]
                }
            },
            {"_id": 1, "createdAt": 1},
        )

        return {str(item["_id"]): item["createdAt"] for item in sub_info}

    except Exception as e:
        utils.raise_exception(e=e)
