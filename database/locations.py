from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_all_non_reg_club_locations_db():
    """Get all non registered club locations"""

    try:
        locations = list(mongodb_client[DBInfo.database][CollInfo.locations].find())

        if not locations:
            return []

        for location in locations:
            location["_id"] = str(location.get("_id"))

        return locations

    except Exception as e:
        utils.raise_exception(e=e)


async def get_non_reg_club_location_name(location_id: str):
    """get_non_reg_club_location_name"""

    try:
        return mongodb_client[DBInfo.database][CollInfo.locations].find_one(
            {"_id": ObjectId(location_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_location_name_db(location_id: str):
    """Get location doc with name from location_id

    Args:
        location_id (str): location_id

    Returns:
        Dict: location_name
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.locations].find_one(
            {"_id": ObjectId(location_id)}, {"_id": 0, "name": 1}
        )

    except Exception as e:
        utils.raise_exception(e=e)
