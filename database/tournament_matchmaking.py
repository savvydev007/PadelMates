import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def tournament_matchmaking_update_arrived(activity_record_id, player, arrived):
    """Update arrived in tournament matchmaking

    Args:
        activity_record_id: str
        player: str
        arrived: bool

    Returns:
        mongodc doc
    """
    try:
        return mongodb_client[DBInfo.database][
            CollInfo.tournament_matchmakings
        ].update_one(
            {
                "activity_record_id": activity_record_id,
                "record.summary.player_info.player_id": player,
            },
            {"$set": {"record.summary.$.arrived": arrived}},
        )

    except Exception as e:
        utils.raise_exception(e=e)
