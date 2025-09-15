from bson import ObjectId
from pymongo import ReturnDocument

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def update_division_info_db(
    division_id: str, data: schemas.UpdateDivision, session=None
):
    """Update season of a league

    Args:
        division_id (str):  Object id of in division
        data (schemas.UpdateDivision): Update data for division.
        session: pymongo.client_session.ClientSession.
    Returns:
        Dict: Updated Season Info
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.division].find_one_and_update(
            {"_id": ObjectId(division_id)},
            {"$set": data.dict(exclude_none=True)},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_division_info_list_for_season_from_db(season_id: str):
    """Fetches the division info list from db

    Args:
        season_id (str):  unique identifier of season

    Returns:
        List: All info of division list in the form of a dict
    """

    try:
        division_list = list(
            mongodb_client[DBInfo.database][CollInfo.division].find(
                {"seasonId": season_id, "removed": {"$ne": True}, "draft": False}
            )
        )
        for division in division_list:
            division["_id"] = str(division.get("_id"))
        return division_list
    except Exception as e:
        utils.raise_exception(e=e)
