import time

from bson.objectid import ObjectId
from pymongo import ReturnDocument

import database
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def get_all_rewards_from_db(club_id: str):
    """Get all rewards of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of Reward documents of a club from the database.
    """

    try:
        rewards = list(
            mongodb_client[DBInfo.database][CollInfo.rewards].find(
                {"club_id": club_id, "removed": {"$ne": True}}
            )
        )

        for reward in rewards:
            reward["_id"] = str(reward["_id"])

        return rewards
    except Exception as e:
        utils.raise_exception(e=e)


async def get_a_reward_from_db(reward_id: str):
    """Get a reward from the database.

    Args:
        reward_id (str): Reward ID

    Returns:
        Dict: A Reward document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.rewards].find_one(
            {"_id": ObjectId(reward_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_reward_system_from_db(club_id: str):
    """Get the reward_system from the database.

    Args:
        club_id (str): Club ID

    Returns:
        Dict: A reward_system document from the database.
    """

    try:
        data = mongodb_client[DBInfo.database][CollInfo.clubs].find_one(
            {"_id": club_id},
            # {"reward_system"}  # Include only reward_system field
        )

        if data:
            # Extract the reward system data
            reward_system_data = data.get("reward_system", {})

            # Map the retrieved data to the Pydantic model
            reward_system = schemas.RewardSystem(**reward_system_data)

            return reward_system.dict()

        return {}  # Return an empty dictionary if no data found

    except Exception as e:
        utils.raise_exception(e=e)


async def update_reward_system_attributes(club_id: str, attributes: dict):
    """Update multiple attributes of the reward_system in the database.

    Args:
        club_id (str): Club ID
        attributes (dict): Dictionary of attributes and their new values

    Returns:
        None
    """
    try:
        # Prepare update operation
        update_operation = {
            "$set": {
                f"reward_system.{attr}": value for attr, value in attributes.items()
            }
        }

        # Perform update operation
        mongodb_client[DBInfo.database][CollInfo.clubs].update_one(
            {"_id": club_id}, update_operation
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def add_reward_in_db(request_body: schemas.Reward):
    """Add a Reward to the database.

    Args:
        request_body (schemas.Reward): Reward Schema

    Returns:
        InsertOneResult: A MongoDB InsertOneResult object.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.rewards].insert_one(
            request_body.dict()
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_reward_in_db(reward_id: str, request_body: schemas.UpdateReward):
    """Update a Reward in the database.

    Args:
        reward_id (str): Reward ID
        request_body (schemas.UpdateReward): Update Reward Schema

    Returns:
        Dict: An updated Reward document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.rewards].find_one_and_update(
            {"_id": ObjectId(reward_id), "removed": {"$ne": True}},
            {"$set": request_body.dict()},
            return_document=ReturnDocument.AFTER,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_reward_from_db(reward_id: str):
    """Remove a Reward from the database.

    Args:
        reward_id (str): Reward ID

    Returns:
        Dict: The deleted Reward document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.rewards].find_one_and_update(
            {"_id": ObjectId(reward_id), "removed": {"$ne": True}},
            {"$set": {"removed": True}},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_info_of_followers_for_reward(club_id: str):
    """Get player info and follower id of followers of a specific club for players page"""

    try:
        # Get followers of given club_id
        followers_cursor = mongodb_client[DBInfo.database][CollInfo.followers].find(
            {"club_id": club_id}, {"_id": 1, "player_id": 1, "club_coin": 1}
        )
        followers = list(followers_cursor)

        if not followers:
            return []

        # Prepare player_ids list
        player_ids = [follower["player_id"] for follower in followers]

        # Batch fetch player info and levels
        player_infos = await database.get_player_user_stat_info_or_doesnt_exists(
            player_ids
        )
        player_levels = await database.get_player_user_level(
            [info["mongodb_id"] for info in player_infos]
        )

        # Create a mapping of player_id to player_info and player_level
        player_info_dict = {info["firebaseUID"]: info for info in player_infos}
        player_level_dict = {level["mongodb_id"]: level for level in player_levels}

        # Update followers with player info and level
        for follower in followers:
            follower["_id"] = str(follower["_id"])
            player_info = player_info_dict.get(follower["player_id"], {})
            player_level = player_level_dict.get(player_info.get("mongodb_id", ""), {})

            follower.update(player_info)
            follower.update(player_level)

        return [follower for follower in followers if follower]

    except Exception as e:
        utils.raise_exception(e=e)


async def purchase_a_reward_from_db(player_id: str, reward_id: str, club_id: str):
    """Use player id and reward id to purchase a specific reward from database"""

    try:
        # Retrieve follwer details
        follower = mongodb_client[DBInfo.database][CollInfo.followers].find_one(
            {"club_id": club_id, "player_id": player_id}
        )
        assert follower is not None, "follower not found for player_id: {player_id}"

        # Retrieve player details
        player = await database.get_player_user_name_photo_or_doesnt_exists(player_id)
        assert player is not None, "player not found for player_id: {player_id}"

        # Retrieve reward details
        reward = mongodb_client[DBInfo.database][CollInfo.rewards].find_one(
            {"_id": ObjectId(reward_id), "removed": {"$ne": True}}
        )
        assert reward is not None, "Reward not found for reward_id: {reward_id}"

        if reward["coin"] > follower.get("club_coin", 0):
            required_coins = reward["coin"] - follower.get("club_coin", 0)
            utils.raise_exception(
                message=f"Player has fewer club coins than required. Player needs {required_coins} more coins to purchase the reward.",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        # Update player schema "club coin" after purchase if successful
        coins_left = follower.get("club_coin", 0) - reward["coin"]
        mongodb_client[DBInfo.database][CollInfo.followers].find_one_and_update(
            {"club_id": club_id, "player_id": player_id},
            {"$set": {"club_coin": coins_left}},
            return_document=ReturnDocument.AFTER,
        )

        # Create and Return History Dictionary
        timestamp = int(time.time() * 1000)
        history = {
            "club_id": club_id,
            "player_id": player_id,
            "player_name": player.get("name", "Unknown"),
            "photo_url": reward["photo_url"],
            "bought_at": timestamp,
            "reward_id": reward_id,
            "reward_name": reward["name"],
            "coins_spent": reward["coin"],
        }

        return mongodb_client[DBInfo.database][CollInfo.reward_histories].insert_one(
            history
        )

    except Exception as e:
        utils.raise_exception(e=e)
