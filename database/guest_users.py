from typing import Any, Dict, List, Optional

from bson import ObjectId

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def search_guests_by_name_db(
    club_ids: List[str], guest_player_name: Optional[str], limit: int = 0, skip: int = 0
):
    """Search guests by name.
    Noted: club_ids will include its own and child_club ids

    Args:
        guest_player_name (str): Guest name.
        limit (int): Limit.
        skip (int): Skip.

    Returns:
        List[Dict[str, str]]: Guests details.
    """

    try:
        search_filter = {
            "$search": {
                "index": "guest_user_search",
                "autocomplete": {
                    "query": guest_player_name,
                    "path": "name",
                },
            },
        }
        match_filter = {
            "$match": {
                "club_id": {"$in": club_ids},
                "removed": {"$ne": True},
            }
        }
        skip_filter = {"$skip": skip}
        limit_filter = {"$limit": limit}
        project_filter = {
            "$project": {
                "_id": 0,
                "guest_id": {"$toString": "$_id"},
                "name": 1,
            }
        }

        aggregate_pipeline: List[Dict[str, Any]] = []

        if guest_player_name:
            aggregate_pipeline.append(search_filter)

        aggregate_pipeline.append(match_filter)
        if skip > 0:
            aggregate_pipeline.append(skip_filter)

        if limit > 0:
            aggregate_pipeline.append(limit_filter)

        aggregate_pipeline.append(project_filter)

        return list(
            mongodb_client[DBInfo.database][CollInfo.guest_users].aggregate(
                aggregate_pipeline
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_guest_activities_db(club_id, name):
    """Get guest activity record ids list

    Args:
        club_id: str
        name: str (Guest name)

    Returns:
        List[str]
    """
    user_doc = mongodb_client[DBInfo.database][CollInfo.guest_users].find_one(
        {"club_id": club_id, "name": name}, {"_id": 0, "activity_record_ids": 1}
    )
    if user_doc:
        return user_doc.get("activity_record_ids", [])

    return []


async def insert_guest_user_activity(club_id, name, activity_record_id):
    """Insert a document to guest user if it doesn't exist

    Args:
        club_id: str
        name: str (Guest name)
        activity_record_id: str

    Returns:
        mongo update
    """
    return mongodb_client[DBInfo.database][CollInfo.guest_users].update_one(
        {"club_id": club_id, "name": name},
        {"$addToSet": {"activity_record_ids": activity_record_id}},
        upsert=True,
    )


async def remove_guest_user_activity(club_id, name, activity_record_id):
    """Remove a document from guest user if it doesn't exist

    Args:
        club_id: str
        name: str (Guest name)
        activity_record_id: str

    Returns:
        mongo update
    """
    return mongodb_client[DBInfo.database][CollInfo.guest_users].update_one(
        {"club_id": club_id, "name": name},
        {"$pull": {"activity_record_ids": activity_record_id}},
    )


async def get_club_guest_users_db(
    club_ids: List[str], guest_user_id: Optional[str], limit: int = 0, skip: int = 0
):
    """Get club's guest activity record ids list

    Args:
        club_ids: List[str]
        guest_user_id: Optional[str]
        limit: int
        skip: int

    Returns:
        List[str]
    """
    try:

        query: Dict[str, Any] = {"club_id": {"$in": club_ids}, "removed": {"$ne": True}}
        if guest_user_id:
            query["_id"] = ObjectId(guest_user_id)

        return list(
            mongodb_client[DBInfo.database][CollInfo.guest_users]
            .find(query)
            .skip(skip)
            .limit(limit)
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_guest_user_db(
    guest_user_id: str, guest_user_dict: schemas.UpdateGuestUserInfo
):
    """
    Update an existing guest user for a club.

    Args:
        guest_user_id (str): Id of the guest user to be updated.
        guest_user_dict (str): Info of the guest user to be updated.

    Returns:
        Optional[pymongo.results.UpdateResult]: Information about the updated guest user.
    """
    try:
        guest_user_update_dict = guest_user_dict.dict(exclude_none=True)
        return mongodb_client[DBInfo.database][CollInfo.guest_users].update_one(
            {
                "_id": ObjectId(guest_user_id),
                "removed": {"$ne": True},
            },
            {"$set": guest_user_update_dict},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_guest_user(guest_user_id: str):
    """
    Remove a guest user
    Args:
        guest_user_id: str
    Returns:
        mongo update
    """
    return mongodb_client[DBInfo.database][CollInfo.guest_users].update_one(
        {"_id": ObjectId(guest_user_id)}, {"$set": {"removed": True}}
    )


async def get_guest_user_by_id(guest_user_id: str):
    """
    Get guest user by id

    Args:
        guest_user_id: str

    Returns:
        Optional[Dict[str, Any]]
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.guest_users].find_one(
            {"_id": ObjectId(guest_user_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def create_guest_user_database(guest_user_data: schemas.CreateGuestUserInfo):
    """
    Create a new guest user.

    Args:
        guest_user_data (schemas.CreateGuestUserInfo): Guest user information.

    Returns:
        Optional[pymongo.results.InsertOneResult]: Information about the guest user.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.guest_users].insert_one(
            guest_user_data.dict()
        )

    except Exception as e:
        utils.raise_exception(e=e)
