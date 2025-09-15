from typing import Any, Dict, List

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_clubs_next_reward_coins_db(club_reward_coin_dicts: List[Dict[str, Any]]):
    """Get next reward coins

    Args:
        club_reward_coin_dict (List[Dict[str, Any]]): dict of club_id and club_coin
            [
                {
                    "club_id": club_id,
                    "club_coin": club_coin,
                },
                ...
            ]

    Returns:
        List[dict]: list of next reward coins of clubs
    """

    try:
        # Query to get next reward coins
        # Sort the rewards in ascending order of coins
        # Get the first reward with coins greater than club coins
        # reward = list(
        #     mongodb_client[DBInfo.database][CollInfo.rewards]
        #     .find(
        #         {
        #             "club_id": club_id,
        #             "status": True,
        #             "coin": {"$gt": club_coin},
        #         },
        #         {"coin": 1},
        #     )
        #     .sort("coin", 1)
        #     .limit(1)
        # )

        club_reward_coin_dicts_query = [
            {
                "club_id": club_reward_coin_dict["club_id"],
                "coin": {"$gt": club_reward_coin_dict["club_coin"]},
            }
            for club_reward_coin_dict in club_reward_coin_dicts
        ]

        # Query to get next reward coins
        # Sort the rewards in ascending order of coins
        # Get the first reward with coins greater than club coins for each club

        return list(
            mongodb_client[DBInfo.database][CollInfo.rewards].aggregate(
                [
                    {
                        "$match": {
                            "$or": club_reward_coin_dicts_query,
                            "status": True,
                            "removed": {"$ne": True},
                        }
                    },
                    {"$sort": {"coin": 1}},
                    {
                        "$group": {
                            "_id": "$club_id",
                            "coin": {"$first": "$coin"},
                        }
                    },
                ]
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_clubs_with_rewards_db(
    club_ids: List[str],
):
    """Get all clubs with rewards

    Args:
        club_ids (List[str]): list of club ids

    Returns:
        List[dict]: list of clubs with rewards
            {
                club_id: club_id,
                active_reward_system: True,
            }
    """

    try:
        # Query to get all clubs with rewards
        # Get all rewards for each club
        # Sort the rewards in ascending order of coins
        # Get the first reward with coins greater than club coins

        return list(
            mongodb_client[DBInfo.database][CollInfo.rewards].aggregate(
                [
                    {
                        "$match": {
                            "club_id": {"$in": club_ids},
                            "status": True,
                            "removed": {"$ne": True},
                        },
                    },
                    # take only one reward for each club
                    {
                        "$group": {
                            "_id": "$club_id",
                        }
                    },
                    {
                        "$project": {
                            "_id": 0,
                            "club_id": "$_id",
                            "active_reward_system": {"$literal": True},
                        }
                    },
                ]
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)
