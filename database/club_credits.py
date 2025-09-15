import math
from math import isnan
from typing import Any, Dict, List, Optional

from bson import ObjectId
from dateutil.relativedelta import relativedelta
from pymongo import ReturnDocument, UpdateOne

import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_all_credits_info_of_club_db(
    club_ids: List[str],
    player_id: str,
    is_parent: bool,
    show_expired: bool = False,
    show_removed: bool = False,
    limit: int = 0,
    skip: int = 0,
):
    """
    Get all club credits entries that have expired.

    Returns:
        list: A list of club credits entries that have expired.
    """
    try:
        filter_query: Dict[str, Any] = {}

        if club_ids:
            filter_query["club_id"] = {"$in": club_ids}

        if player_id:
            filter_query["player_id"] = player_id

        if not show_expired:
            filter_query["expire_at"] = {"$gt": utils.get_current_datetime_in_utc()}

        if not show_removed:
            filter_query["removed"] = {"$ne": True}

        if not is_parent:
            filter_query["allow_usage_in_child_clubs"] = {"$ne": False}

        pipeline: List[Dict[str, Any]] = [
            {"$match": filter_query},
            {
                "$lookup": {
                    "from": CollInfo.clubs,
                    "localField": "club_id",
                    "foreignField": "_id",
                    "as": "club_info",
                }
            },
            {"$unwind": "$club_info"},
            {
                "$addFields": {
                    "club_name": "$club_info.name",
                    "parent_club_id": "$club_info.parentClubId",
                }
            },
            {
                "$project": {
                    "credits_id": {"$toString": "$_id"},
                    "club_id": 1,
                    "player_id": 1,
                    "credit_package_id": 1,
                    "credit_package_title": 1,
                    "type": 1,
                    "purchased_price": 1,
                    "purchased_credits": 1,
                    "remaining_credits": 1,
                    "note": 1,
                    "expire_at": 1,
                    "expired": 1,
                    "removed": 1,
                    "createdAt": 1,
                    "updatedAt": 1,
                    "club_name": 1,
                    "parent_club_id": 1,
                    "allow_usage_in_child_clubs": 1,
                }
            },
            {"$sort": {"expire_at": 1}},
            {"$skip": skip},
        ]

        if limit and limit > 0:
            pipeline.append({"$limit": limit})

        return list(
            mongodb_client[DBInfo.database][CollInfo.credits].aggregate(pipeline)  # type: ignore
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_credits_of_a_player(player_id: str, club_ids: List[str]):
    """Get credits of a player of a club.

    Args:
        player_id (str): player id
        club_id (str): club id

    Returns:
        int: credits of a player of a club
    """

    try:
        pipeline: List[Dict[str, Any]] = [
            {"$match": {"player_id": player_id, "club_id": {"$in": club_ids}}},
            {"$group": {"_id": None, "total_credits": {"$sum": "$remaining_credits"}}},
        ]

        result = list(
            mongodb_client[DBInfo.database][CollInfo.credits].aggregate(pipeline)  # type: ignore
        )
        if result:
            return result[0].get("total_credits", 0)
        else:
            return 0

    except Exception as e:
        utils.raise_exception(e=e)


async def get_club_credits_from_credit_package_id_db(
    club_id: str,
    credit_package_id: str,
    show_expired: bool = False,
    show_removed: bool = False,
    limit: int = 0,
    skip: int = 0,
):
    """
    Retrieves club credits based on credit package ID with specified filters.

    Parameters:
    - club_id (str): The ID of the club.
    - credit_package_id (str): The ID of the credit package.
    - show_expired (bool): Flag to indicate whether to include expired credits.
    - show_removed (bool): Flag to indicate whether to include removed credits.
    - limit (int): Maximum number of documents to retrieve.
    - skip (int): Number of documents to skip from the beginning.

    Returns:
    - list: A list of club credits that match the specified criteria.
    """

    try:
        filter_query: Dict[str, Any] = {
            "club_id": club_id,
            "credit_package_id": credit_package_id,
        }

        if not show_expired:
            filter_query["expire_at"] = {"$gt": utils.get_current_datetime_in_utc()}

        if not show_removed:
            filter_query["removed"] = {"$ne": True}

        return list(
            mongodb_client[DBInfo.database][CollInfo.credits]
            .find(
                filter_query,
                {
                    "credits_id": {"$toString": "$_id"},
                    "club_id": 1,
                    "player_id": 1,
                    "player_name": 1,
                    "player_email": 1,
                    "credit_package_id": 1,
                    "credit_package_title": 1,
                    "type": 1,
                    "purchased_price": 1,
                    "purchased_credits": 1,
                    "remaining_credits": 1,
                    "note": 1,
                    "expire_at": 1,
                    "expired": 1,
                    "removed": 1,
                    "createdAt": 1,
                    "updatedAt": 1,
                },
            )
            .skip(skip)
            .limit(limit)
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_credits_info_db(credits_id):
    """
    Get all club credits entries that have expired.

    Returns:
        list: A list of club credits entries that have expired.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.credits].find_one(
            {"_id": ObjectId(credits_id), "removed": {"$ne": True}},
            {
                "credits_id": {"$toString": "$_id"},
                "club_id": 1,
                "player_id": 1,
                "credit_package_id": 1,
                "type": 1,
                "purchased_price": 1,
                "purchased_credits": 1,
                "remaining_credits": 1,
                "note": 1,
                "expire_at": 1,
                "expired": 1,
                "removed": 1,
                "createdAt": 1,
                "updatedAt": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def create_club_credits_db(club_credits_dict: Dict[str, Any]):
    """
    Create a new credit history.

    Args:
        club_credits_dict (dict): Credits information.

    Returns:
        Optional[pymongo.results.InsertOneResult]: Information about the created credits.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.credits].insert_one(
            club_credits_dict
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_club_credits_db(credits_id: str, credits_info_dict: Dict[str, Any]):
    """
    Update a credit info for a club.

    Args:
        credits_info_dict (dict): Credits information.

    Returns:
        Optional[pymongo.results.UpdateOneResult]: Information about the created credits.
    """
    try:
        filters = {
            "_id": ObjectId(credits_id),
            "removed": {"$ne": True},
        }

        increment_credits = credits_info_dict.pop("increment_credits", 0)
        update_query = {"$set": credits_info_dict}

        # If increment_credits is present in the credits_info_dict, then update the remaining_credits
        # To increment the remaining_credits, increment_credits should be a positive number
        # To decrement the remaining_credits, increment_credits should be a negative number
        current_remaining_credits = mongodb_client[DBInfo.database][
            CollInfo.credits
        ].find_one(filters)

        if isinstance(increment_credits, int) or isinstance(increment_credits, float):
            if increment_credits < 0:
                filters["remaining_credits"] = {"$gte": abs(increment_credits)}

            if current_remaining_credits and current_remaining_credits.get(
                "remaining_credits"
            ):
                increment_credits += current_remaining_credits.get("remaining_credits")

            update_query["$set"]["remaining_credits"] = increment_credits

        return mongodb_client[DBInfo.database][CollInfo.credits].find_one_and_update(
            filters, update_query
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def delete_credits_db(club_id: str, credits_id: str):
    """
    Mark a credits as removed.

    Args:
        club_id (str): Identifier of the club.
        credits_id (str): Identifier of the credits to be marked as removed.

    Returns:
        Optional[dict]: Information about the removed credits.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.credits].find_one_and_update(
            {
                "_id": ObjectId(credits_id),
                "club_id": club_id,
                "removed": {"$ne": True},
            },
            {
                "$set": {
                    "removed": True,
                    "updatedAt": utils.get_current_datetime_in_utc(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_club_credits_to_expire_db():
    """
    Get all club credits entries that have expired.

    Returns:
        list: A list of club credits entries that have expired.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.credits].find(
                {
                    "expire_at": {"$lte": utils.get_current_datetime_in_utc()},
                    "removed": {"$ne": True},
                    "expired": {"$ne": True},
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def expire_club_credits_db(club_credits_id: str):
    """
    Mark a club credits entry as expired.

    Args:
        club_credits_id (str): The ID of the club credits entry to be marked as expired.

    Returns:
        pymongo.results.UpdateResult: The result of the update operation.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.credits].update_one(
            {"_id": ObjectId(club_credits_id)},
            {
                "$set": {
                    "expired": True,
                    "updatedAt": utils.get_current_datetime_in_utc(),
                }
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_remaining_credits_db(
    club_id: str,
    player_id: str,
    amount: int,
    operation: str,
):
    """
    Get total remaining credits.

    Returns:
        int
    """
    try:
        # get parent club_id for credit calculation
        parent_id = await internal.get_credit_hierachy_club_ids(club_id)
        filter_query: Dict[str, Any] = {}

        filter_query["club_id"] = {"$in": [club_id, parent_id]}
        filter_query["player_id"] = player_id
        filter_query["expire_at"] = {"$gt": utils.get_current_datetime_in_utc()}
        filter_query["removed"] = {"$ne": True}
        filter_query["expired"] = {"$ne": True}

        if operation == "SUB":
            pipeline = [
                {"$match": filter_query},
                {
                    "$group": {
                        "_id": None,
                        "total_remaining_credits": {"$sum": "$remaining_credits"},
                    }
                },
            ]

            result = list(
                mongodb_client[DBInfo.database][CollInfo.credits].aggregate(pipeline)
            )

            if result == [] or result[0]["total_remaining_credits"] - amount < 0:
                return {
                    "error": True,
                    "message": "Credit used is greater than available credit of player.",
                }
            pipeline = [
                {"$match": filter_query},
                {"$sort": {"expire_at": 1}},
                {"$project": {"_id": 1, "remaining_credits": 1}},
            ]
            res = list(
                mongodb_client[DBInfo.database][CollInfo.credits].aggregate(pipeline)
            )
            update_operations = []
            for item in res:
                if amount == 0:
                    break
                if amount - item["remaining_credits"] > 0:
                    amount = amount - item["remaining_credits"]
                    item["remaining_credits"] = 0

                else:
                    item["remaining_credits"] = item["remaining_credits"] - amount
                    amount = 0
                filter_query = {"_id": item["_id"]}
                update_query = {
                    "$set": {"remaining_credits": item["remaining_credits"]}
                }

                # Add the update request to the list
                update_operations.append(UpdateOne(filter_query, update_query))

            result = mongodb_client[DBInfo.database][CollInfo.credits].bulk_write(
                update_operations
            )  # type: ignore
        elif operation == "ADD":
            club_credits_dict = schemas.ClubCredits(
                club_id=club_id,
                player_id=player_id,
                type="CLUB_CREDITS",
                purchased_credits=amount,
                remaining_credits=amount,
                note="Refunded.",
                expire_at=(
                    utils.get_current_datetime_in_utc() + relativedelta(months=12)
                ),
            )
            await create_club_credits_db(club_credits_dict.dict())

        return {"error": False, "message": "Updated."}

    except Exception as e:
        utils.raise_exception(e=e)


async def get_available_credit_info_of_players(
    club_id: str, player_ids: List[str], parent_id: Optional[str] = None
):
    """
    Retrieves the available credit information for players within specified clubs.

    This function fetches and aggregates the credit information of players based on
    the provided club IDs and player IDs.
    If the `parent_id` is not None,
    it also filters based on the `allow_usage_in_child_clubs` field.

    Parameters:
    -----------
    club_id : str
        A list of club IDs to filter the credit information.
    player_ids : List[str]
        A list of player IDs to filter the credit information.
    parent_id : str
        Parent id. None if there is no parent id.

    Returns:
    --------
    Dict[str, List[Dict[str, Union[str, float]]]]
        A dictionary where the keys are player IDs and the values are lists of dictionaries
        containing credit information for each player. Each dictionary contains:
        - player_id: str
        - club_id: str
        - club_name: str
        - credits: float
    """

    try:
        filter_query = {
            "player_id": {"$in": player_ids},
            "expire_at": {"$gt": utils.get_current_datetime_in_utc()},
            "removed": {"$ne": True},
            "expired": {"$ne": True},
        }

        if parent_id is not None:
            filter_query["$or"] = [
                {"club_id": club_id},
                {
                    "$and": [
                        {"club_id": parent_id},
                        {"allow_usage_in_child_clubs": True},
                    ]
                },
            ]
        else:
            filter_query["club_id"] = club_id

        pipeline: List[Dict[str, Any]] = [
            {"$match": filter_query},
            {
                "$lookup": {
                    "from": CollInfo.clubs,
                    "localField": "club_id",
                    "foreignField": "_id",
                    "as": "club_info",
                }
            },
            {"$unwind": "$club_info"},
            {
                "$group": {
                    "_id": {"player_id": "$player_id", "club_id": "$club_id"},
                    "total_credits": {"$sum": "$remaining_credits"},
                    "club_name": {"$first": "$club_info.name"},
                }
            },
            {
                "$group": {
                    "_id": "$_id.player_id",
                    "credit_info": {
                        "$push": {
                            "player_id": "$_id.player_id",
                            "club_id": "$_id.club_id",
                            "club_name": "$club_name",
                            "credits": "$total_credits",
                        }
                    },
                }
            },
        ]

        player_credit_info = list(
            mongodb_client[DBInfo.database][CollInfo.credits].aggregate(pipeline)  # type: ignore
        )

        if player_credit_info == []:
            return {}

        for item in player_credit_info:
            for player in item["credit_info"]:
                if isinstance(player.get("credits", 0), float):
                    data = player.get("credits", 0)
                    if math.isnan(data) or math.isinf(data):
                        player["credits"] = 0.0

        return {player["_id"]: player["credit_info"] for player in player_credit_info}

    except Exception as e:
        utils.raise_exception(e=e)
