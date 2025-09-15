from typing import List

from bson import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_slots_from_db(slot_ids: List[ObjectId]):
    """Get slots from the database.

    Args:
        slot_ids List[ObjectId]: slot ID

    Returns:
        Dict: A list of slot document from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.slots].find(
                {"_id": {"$in": slot_ids}}
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)
