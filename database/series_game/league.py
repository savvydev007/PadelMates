from typing import Union

from bson import ObjectId
from pymongo import ReturnDocument

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def update_league_info_db(
    league_id: str,
    data: Union[schemas.BaseCrudLeague, schemas.League, schemas.DraftLeague],
    session=None,
):
    """Update season of a league
    Args:
        league_id (str):  Unique id of the league
        data (schemas.BaseCrudLeague): Update data for  league.
        session: pymongo.client_session.ClientSession.
    Returns:
        Dict: Updated league Info
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.league].find_one_and_update(
            {"_id": ObjectId(league_id)},
            {"$set": data.dict(exclude_none=True)},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
    except Exception as e:
        utils.raise_exception(e=e)
