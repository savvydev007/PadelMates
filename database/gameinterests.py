from typing import List

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_player_user_preferred_play_times_with_mongodb_userid(mongodb_id: str):
    """Get player preferred play times by player id.

    Args:
        player_id (str): Player id.

    Returns:
        Dict[str, str]: Player preferred play times.
    """

    try:
        player_preferred_time = list(
            mongodb_client[DBInfo.database][CollInfo.gameinterests].find(
                {"userId": mongodb_id},
                {"_id": 0, "preferred_playtime": "$preferredTime"},
            )
        )

        # Flatten the list of dicts of lists into a list of strings
        just_preferred_time: List[str] = []
        for preferred_time in player_preferred_time:
            just_preferred_time = just_preferred_time + (
                preferred_time["preferred_playtime"] if preferred_time else []
            )
        return {"preferred_playtime": sorted(list(set(just_preferred_time)))}

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_user_level(mongodb_ids: list):
    """Get player level by player id list.

    Args:
        mongodb_ids (list): Player id List.

    Returns:
        List[Dict]: Player level.
    """

    try:
        cursor = mongodb_client[DBInfo.database][CollInfo.gameinterests].aggregate(
            [
                {"$match": {"userId": {"$in": mongodb_ids}}},
                {"$group": {"_id": "$userId", "avg_level": {"$avg": "$level.im"}}},
            ]
        )
        levels = list(cursor)

        # Handle missing levels
        existing_mongodb_ids = {level["_id"] for level in levels}
        for mongodb_id in mongodb_ids:
            if mongodb_id not in existing_mongodb_ids:
                levels.append({"_id": mongodb_id, "avg_level": None})

        return [
            {
                "mongodb_id": level["_id"],
                "level": round(level["avg_level"], 1) if level["avg_level"] else None,
            }
            for level in levels
        ]

    except Exception as e:
        utils.raise_exception(e=e)


async def get_players_levels_db(
    game_type: str,
    user_ids: List[str],
):
    """Get player levels by player ids.

    Args:
        game_type (str): game type
        user_ids (List[str]): list of user ids

    Returns:
        List[Dict[str, Any]]: list of player levels
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.gameinterests].find(
                {"userId": {"$in": user_ids}, "gameType": game_type},
                {
                    "_id": 0,
                    "level": "$level.im",
                    "userId": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)
