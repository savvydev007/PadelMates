import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def reward_histories_count(club_id: str):
    """Get the number of reward histories of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        int: The number of reward histories of a club from the database.
    """

    try:
        return mongodb_client[DBInfo.database][
            CollInfo.reward_histories
        ].count_documents({"club_id": club_id})

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_reward_histories_from_db(club_id: str):
    """Get all reward histories of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of Reward History documents of a club from the database.
    """

    try:
        reward_histories = list(
            mongodb_client[DBInfo.database][CollInfo.reward_histories].find(
                {"club_id": club_id}
            )
        )

        for history in reward_histories:
            history["_id"] = str(history["_id"])

        return reward_histories

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_reward_histories_from_db(player_id: str):
    """Get all reward histories of a player from the database.

    Args:
        player_id (str): Player ID

    Returns:
        List: A list of Reward History documents of a player from the database.
    """

    try:
        reward_histories = list(
            mongodb_client[DBInfo.database][CollInfo.reward_histories].find(
                {"player_id": player_id}
            )
        )

        club_ids = [history["club_id"] for history in reward_histories]

        club_info_map = {
            item["_id"]: item["name"]
            for item in list(
                mongodb_client[DBInfo.database][CollInfo.clubs].find(
                    {"_id": {"$in": club_ids}}, {"name": 1}
                )
            )
        }

        for history in reward_histories:
            history["_id"] = str(history["_id"])
            history["club_name"] = club_info_map.get(history["club_id"], "Unknown")

        return reward_histories

    except Exception as e:
        utils.raise_exception(e=e)
