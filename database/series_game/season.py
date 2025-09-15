from bson import ObjectId
from pymongo import ReturnDocument

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def update_season_info_db(
    season_id: str, data: schemas.UpdateLeagueSeason, session=None
):
    """Update season of a league

    Args:
        season_id (str):  Unique id of the season
        data (schemas.LeagueSeason): Update data for  season.
        session: pymongo.client_session.ClientSession.
    Returns:
        Dict: Updated Season Info
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.season].find_one_and_update(
            {"_id": ObjectId(season_id)},
            {"$set": data.dict(exclude_none=True)},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
    except Exception as e:
        utils.raise_exception(e=e)
