from typing import List

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_players_level_assessment_db(
    game_type: str,
    player_emails: List[str],
):
    """Get player level assessment by player emails.

    Args:
        game_type (str): game type
        player_emails (List[str]): list of player emails

    Returns:
        List[Dict[str, Any]]: list of player level assessments
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.feedbacks].aggregate(
                [
                    {
                        "$match": {
                            "gameType": game_type,
                            "playerEmail": {"$in": player_emails},
                        }
                    },
                    {"$sort": {"createdAt": -1}},
                    # group them by playerEmail and push the max 1st 21 levelAsses into an array
                    {
                        "$group": {
                            "_id": "$playerEmail",
                            "levelAssessments": {"$push": "$levelAsses"},
                        }
                    },
                    # project the first 21 levelAsses and average them
                    {
                        "$project": {
                            "_id": 0,
                            "playerEmail": "$_id",
                            "avg_level_assess": {
                                "$round": [
                                    {"$avg": {"$slice": ["$levelAssessments", 21]}},
                                    1,
                                ],
                            },
                        },
                    },
                ]
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_players_level_assessment_for_anonymous_user_db(user_email):
    try:
        # last_21_reviews
        return list(
            mongodb_client[DBInfo.database][CollInfo.feedbacks].aggregate(
                [
                    {"$match": {"playerEmail": user_email}},
                    {"$sort": {"createdAt": -1}},
                    {"$group": {"_id": "$email", "doc": {"$first": "$$ROOT"}}},
                    {"$replaceRoot": {"newRoot": "$doc"}},
                    {"$sort": {"createdAt": -1}},
                    {"$limit": 21},
                ]
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)
