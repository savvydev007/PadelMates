from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_player_address(player_id: str):
    """Get player address by player id.

    Args:
        player_id (str): Player id.

    Returns:
        dict: Player id and address.
    """

    try:
        player_membership_info = list(
            mongodb_client[DBInfo.database][CollInfo.membershipinfos]
            .find({"player_id": player_id}, {"_id": 0, "player_id": 1, "address": 1})
            .sort("_id", -1)
            .limit(1)
        )

        return player_membership_info[0] if player_membership_info else None

    except Exception as e:
        utils.raise_exception(e=e)


async def get_membership_info(membership_id: str):
    """Gets name, club_id, discount, information of the given membership_id.

    Args:
        membership_id (str) : ID of membership.

    Returns:
        membership (dict) : Membership.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
            {"_id": ObjectId(membership_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)
