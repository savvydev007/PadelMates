from bson import ObjectId
from pymongo import ReturnDocument

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def get_all_coaches_from_db(club_id: str):
    """Get all coaches of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of Coach documents of a club from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.coaches].find(
                {"club_id": club_id, "removed": {"$ne": True}}
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_a_coach_from_db(coach_id: str):
    """Get a coach from the database.

    Args:
        coach_id (str): Coach ID

    Returns:
        Dict: A Coach document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.coaches].find_one(
            {"_id": ObjectId(coach_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def add_coach_in_db(request_body: schemas.Coach):
    """Add a Coach to the database.

    Args:
        request_body (schemas.Coach): Coach Schema

    Returns:
        InsertOneResult: A MongoDB InsertOneResult object.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.coaches].insert_one(
            request_body.dict()
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_coach_in_db(coach_id: str, request_body: schemas.UpdateCoach):
    """Update a Coach in the database.

    Args:
        coach_id (str): Coach ID
        request_body (schemas.UpdateCoach): Update Coach Schema

    Returns:
        Dict: An updated Coach document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.coaches].find_one_and_update(
            {"_id": ObjectId(coach_id), "removed": {"$ne": True}},
            {"$set": request_body.dict(exclude_none=True)},
            return_document=ReturnDocument.AFTER,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_coach_from_db(coach_id: str):
    """Remove a Coach from the database.

    Args:
        coach_id (str): Coach ID

    Returns:
        Dict: The deleted Coach document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.coaches].find_one_and_update(
            {"_id": ObjectId(coach_id), "removed": {"$ne": True}},
            {"$set": {"removed": True}},
        )

    except Exception as e:
        utils.raise_exception(e=e)
