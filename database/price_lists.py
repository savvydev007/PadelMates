from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_price_list_id_slot_ids_db(price_list_id: str):
    """Get all slot ids from a price list.

    Args:
        price_list_id (str): Price list ID

    Returns:
        Dict: A dictionary of slot ids from a price list.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.price_lists].find_one(
            {"_id": ObjectId(price_list_id)}, {"_id": 0, "slot_ids": 1}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_active_default_price_list_for_club_id_db(club_id: str):
    """
    Retrieve the active default price list for a specific club from the database.

    Args:
        club_id (str): Unique identifier for the club.

    Returns:
        dict: The active default price list document for the specified club.
    """

    try:
        # Query the database to find the active default price list for the given club
        return mongodb_client[DBInfo.database][CollInfo.price_lists].find_one(
            {"club_id": club_id, "active": True, "default": True}
        )
    except Exception as e:
        utils.raise_exception(e=e)
