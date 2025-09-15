from typing import List

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_chats_seen_status_db(activity_record_ids: List[ObjectId], user_id: str):
    """Get chat seen status from database

    Args:
        activity_record_ids (List[ObjectId]): list of activity record ids

    Returns:
        list: list of chat seen status
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.chatChannelMembers].find(
                {"channelId": {"$in": activity_record_ids}, "userId": user_id},
                {"channelId": 1, "seen": 1},
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)
