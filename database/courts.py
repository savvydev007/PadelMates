from typing import List, Optional

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_all_court_ids_and_court_name(club_id: str):
    """Get all court ids and court name of a club from the database.
       Courts visible to players only.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of court ids and court name of a club from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {
                    "club_id": club_id,
                    "club_only": {"$ne": True},
                    "removed": {"$ne": True},
                },
                {
                    "_id": 0,
                    "court_id": {"$toString": "$_id"},
                    "court_name": "$name",
                    "slot_duration": 1,
                },
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_sport_type_by_club_id(club_id: str):
    """Get the first court available of a club and its sport type from the database.
       Courts visible to players only.

    Args:
        club_id (str): Club ID

    Returns:
        Dict: court id and court sport type of the first one available
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.courts].find_one(
            {"club_id": club_id},
            {
                "_id": 0,
                "court_id": {"$toString": "$_id"},
                "sport_type": 1,
            },
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_facility_court_ids_and_court_name(club_id: str):
    """Get facility court ids and court name of a club from the database.
       Courts visible to clubs only.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of court ids and court name of a club from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {
                    "club_id": club_id,
                    "club_only": True,
                    "removed": {"$ne": True},
                },
                {"_id": 0, "court_id": {"$toString": "$_id"}, "court_name": "$name"},
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_court_info_db(club_id: str, sport_type: Optional[str] = None):
    """Get all courts of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of Court documents of a club from the database.
    """
    find_filter = {
        "club_id": club_id,
        "removed": {"$ne": True},
    }
    if sport_type is not None and sport_type != "":
        find_filter["sport_type"] = sport_type  # type: ignore
    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                find_filter,
                {
                    "_id": {"$toString": "$_id"},
                    "club_id": 1,
                    "name": 1,
                    "sport": 1,
                    "indoor": 1,
                    "double": 1,
                    "club_only": 1,
                    "sport_type": 1,
                    "slot_duration": 1,
                    "max_space_inbetween_bookings": 1,
                    "slot_min_distance": 1,
                },
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_name_of_court_ids(court_ids: List[ObjectId]):
    """Get court ids and court name from the database.

    Args:
        court_ids (List[ObjectId]): List of court ids

    Returns:
        List: A list of court ids and court name from the database.
    """

    try:
        if not court_ids:
            return []

        return list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {
                    "_id": {"$in": court_ids},
                    "removed": {"$ne": True},
                },
                {"_id": 0, "court_id": {"$toString": "$_id"}, "name": 1},
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_court_sport_types_db(court_ids):
    """Get court ids and sport types from the database.

    Args:
        court_ids (List[ObjectId]): List of court ids

    Returns:
        List: Returns sport type.
    """
    try:
        if not court_ids:
            return []

        results = list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {
                    "_id": {"$in": court_ids},
                    "removed": {"$ne": True},
                },
                {"_id": 0, "sport_type": 1},
            )
        )

        # Convert sport_type to lowercase
        for result in results:
            if "sport_type" in result:
                result["sport_type"] = result["sport_type"].lower()

        return results

    except Exception as e:
        utils.raise_exception(e=e)


async def get_courts_for_club_id_db(club_id: str):
    """Get courts details from the database for the specific club.

    Args:
        club_id (str): club_id fetched from argument

    Returns:
        List: A list of court ids for that club from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {
                    "club_id": club_id,
                    "removed": {"$ne": True},
                    "club_only": {"$ne": True},
                }
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_court_info_db_by_court_ids(court_ids: List[str]):
    """Get courts info  of a given court club from the database.

    Args:
        court_ids (str): Court id list

    Returns:
        List: A list of Court documents of a club from the database.
    """
    court_object_ids = [ObjectId(court_id) for court_id in court_ids]
    find_filter = {
        "_id": {"$in": court_object_ids},
        "removed": {"$ne": True},
    }
    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                find_filter,
                {
                    "_id": {"$toString": "$_id"},
                    "club_id": 1,
                    "name": 1,
                    "sport": 1,
                    "indoor": 1,
                    "double": 1,
                    "club_only": 1,
                    "sport_type": 1,
                    "slot_duration": 1,
                    "max_space_inbetween_bookings": 1,
                    "slot_min_distance": 1,
                },
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)
