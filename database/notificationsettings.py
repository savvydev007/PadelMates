from typing import List

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_global_notification_settings(player_mongo_ids: List[str]):
    """
    Returns global notification settings of players given mongo ids.

    Args:
        player_mongo_ids: List[str] -> list of mongodb ids

    Returns:
        global_notification_info: Dict[str, Dict] -> mongo_id: info
    """
    try:
        # global settings for notification
        return list(
            mongodb_client[DBInfo.database][CollInfo.notification_settings].find(
                {
                    "userId": {"$in": player_mongo_ids},
                },
                {
                    "userId": 1,
                    "allNotifications": 1,
                    "Match": "$newMatchesPosted",
                    "Training": "$newTrainings",
                    "Tournament": "$newTournaments",
                    "invitations": 1,
                },
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_club_notification_settings(club_id: str, player_firebase_ids: List[str]):
    """
    Returns global notification settings of players given firebase ids.

    Args:
        player_firebase_ids: List[str] -> list of mongodb ids

    Returns:
        club_notification_info: Dict[str, Dict] -> firebase: info
    """
    try:
        # club settings for notification
        return list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {
                    "club_id": club_id,
                    "player_id": {"$in": player_firebase_ids},
                },
                {
                    "player_id": 1,
                    "status": 1,
                    "Match": "match_post",
                    "Tournament": "tournament_post",
                    "Training": "training_post",
                },
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)
