from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def increase_discount_code_usage(
    club_id: str,
    discount_code: str,
):
    """Increase the usage of the discount code by 1

    Args:
        discount_code (str): discount code

    Return:
        pymongo.results.UpdateResult: update result
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.discounts].update_one(
            {"club_id": club_id, "code": discount_code, "removed": {"$ne": True}},
            {"$inc": {"used": 1}},
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def check_discount_code_exists(
    club_id: str,
    discount_code: str,
):
    """Check if the discount code exists

    Args:
        discount_code (str): discount

    Return:
        bool: True if exists, False otherwise
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.discounts].find_one(
            {"club_id": club_id, "code": discount_code, "removed": {"$ne": True}},
            {"_id": {"$toString": "$_id"}},
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_club_id_with_discount_id(discount_id: str):
    """Get the club id with the discount id

    Args:
        discount_id (str): discount id

    Return:
        str: club id
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.discounts].find_one(
            {"_id": ObjectId(discount_id)}, {"club_id": 1}
        )
    except Exception as e:
        utils.raise_exception(e=e)
