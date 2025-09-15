import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import pymongo
from bson.objectid import ObjectId
from fastapi import HTTPException

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_player_membership_id_db(club_id: str, player_id: str):
    """Get player membership id from the database.

    Args:
        club_id (str): club id
        player_id (str): player id

    Returns:
        Dict: player member info
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.player_membership].find_one(
            {
                "club_id": club_id,
                "player_id": player_id,
                "memberships": {"$exists": True, "$not": {"$size": 0}},
            },
            {"_id": 0, "membership_id": 1, "player_id": 1, "memberships": 1},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_membership_info_bulk(membership_ids: List[str]):
    """Gets information of the given list of membership_ids.

    Args:
        membership_ids (List[str]) : List of membership IDs.

    Returns:
        List[dict] : List of memberships.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.memberships].find(
                {"_id": {"$in": [ObjectId(m_id) for m_id in membership_ids]}}
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_players_membership_ids_db(club_id: str, player_ids: List[str]):
    """Get players membership ids from the database.

    Args:
        club_id (str): club id
        player_ids (List[str]): player ids

    Returns:
        Dict: player member info
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.player_membership].find(
                {
                    "club_id": club_id,
                    "player_id": {"$in": player_ids},
                    "memberships": {"$exists": True, "$not": {"$size": 0}},
                    # "next_payment": {
                    #     "$gte": await utils.current_utc_timestamp_in_milliseconds()
                    # },
                },
                {"_id": 0, "player_id": 1, "memberships": 1},
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def insert_new_member_db(follower_info: schemas.InsertFollowerDoc):
    # sourcery skip: use-named-expression
    """Insert follower info into the database.

    Args:
        follower_info (Dict[str, Any]): follower info
    """
    try:
        follower = mongodb_client[DBInfo.database][CollInfo.player_membership].find_one(
            {
                "club_id": follower_info.club_id,
                "player_id": follower_info.player_id,
            },
        )

        if follower:
            memberships = follower.get("memberships", [])
            for membership in memberships:
                if membership.get("membership_id") == follower_info.membership_id:
                    # Player already has this membership, raise an exception
                    message = "You are already a member of this membership."
                    raise HTTPException(
                        status_code=400,
                        detail={
                            "message": message,
                            "path": f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                        },
                    )
            # Now `memberships` contains the list of membership objects
            memberships.append(
                {
                    "membership_id": follower_info.membership_id,
                    "subscription_id": follower_info.subscription_id,
                    "start_datetime": int(time.time() * 1000),
                    "end_datetime": None,
                }
            )
            mongodb_client[DBInfo.database][CollInfo.player_membership].update_one(
                {"_id": follower["_id"]},
                {
                    "$set": {
                        # "membership_id": follower_info.membership_id,
                        # "payment_status": follower_info.payment_status,
                        # "next_payment": follower_info.next_payment,
                        # "subscription_id": follower_info.subscription_id,  # Don't needed
                        "memberships": memberships,  # Update memberships list
                    }
                },
            )

            # Create a dummy object to return the inserted_id attribute
            class Object:
                inserted_id: str

            member = Object()
            member.inserted_id = str(follower.get("_id"))
            return member

        else:
            follower = mongodb_client[DBInfo.database][
                CollInfo.player_membership
            ].insert_one(follower_info.dict())

            return follower

    except HTTPException as e:
        # Handle the raised HTTPException here
        print(e.detail)  # Or log the exception detail


async def refund_credit_to_player(player_id: str, club_id: str, credit: int):
    """Refund credit to player.

    Args:
        player_id (str): player id
        club_id (str): club id
        credit (int): credit

    Returns:
        Dict: update result
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.followers].update_one(
            {"player_id": player_id, "club_id": club_id},
            {"$inc": {"credit": credit}},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def refund_credits_to_players(refund_info):
    """Refund credit to player.

    Args:
        refund_info: [
            {
                player_id: firebaseUID
                club_id: 456786
                credit: 45
            },{
                player_id: 2a345678
                club_id: 4567a86
                credit: 45
            }
        ]

    Returns:
        Dict: update result
    """

    try:
        update_operations = []

        for item in refund_info:
            update_query = {"player_id": item["player_id"], "club_id": item["club_id"]}

            update_operation = {"$inc": {"credit": item["credit"]}}

            update_operations.append(pymongo.UpdateOne(update_query, update_operation))

        return mongodb_client[DBInfo.database][CollInfo.followers].bulk_write(
            update_operations
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_number_of_club_followers_db(club_id: str):
    """Get number of followers of a club.

    Args:
        club_id (str): club id

    Returns:
        int: number of followers of a club
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.followers].count_documents(
            {"club_id": club_id, "following": True}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_clubs_followed_by_player_db(player_id: str):
    """Get clubs followed by a player.

    Args:
        player_id (str): player id

    Returns:
        List[Dict]: clubs followed by a player
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {"player_id": player_id, "following": True},
                {"_id": 0, "club_id": 1, "club_coin": 1, "following": 1},
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_filtered_follower_count(data_filter: Dict[str, Any]):
    """Get filtered follower count.

    Args:
        data_filter (Dict[str, any]): data_filter

    Returns:
        int: filtered follower count
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.followers].count_documents(
            data_filter,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_filtered_followers(data_filter: Dict[str, Any], limit: int, skip: int):
    """Get filtered followers.

    Args:
        data_filter (Dict[str, any]): data_filter
        limit (int): limit
        skip (int): skip

    Returns:
        List[Dict]: filtered followers
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.followers]
            .find(
                data_filter,
                {
                    "_id": {"$toString": "$_id"},
                    "player_id": 1,
                    "credit": 1,
                    "followDate": 1,
                    "memberships": 1,
                },
            )
            .skip(skip)
            .limit(limit)
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def add_credits_to_player_db(player_id: str, club_id: str, credits: float):
    """
    Add credits to a player in the database.

    Args:
        player_id (str): Identifier of the player.
        club_id (str): Identifier of the club associated with the player.
        credits (float): Amount of credits to add to the player.

    Returns:
        dict or None: The updated document of the player from the database or None if the player is not found.
    """

    try:
        # Find the player in the database and update the "credit" field
        # upsert a new document if the player is not found
        return mongodb_client[DBInfo.database][CollInfo.followers].find_one_and_update(
            {"player_id": player_id, "club_id": club_id},
            {
                "$inc": {"credit": credits},
                "$setOnInsert": {
                    "following": True,
                    "membership_id": None,
                    "club_coin": 0,
                    "notification": {
                        "status": True,
                        "match_post": True,
                        "tournament_post": True,
                        "training_post": True,
                    },
                    "chat_id": None,
                    "payment_status": None,
                    "next_payment": None,
                },
            },
            upsert=True,
            return_document=pymongo.ReturnDocument.AFTER,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_followers_from_membership_id_db(membership_id: str):
    """
    Retrieve a list of followers from the MongoDB database based on the provided membership ID.

    Args:
        membership_id (str): The unique identifier for a user's membership.

    Returns:
        list: A list of follower documents from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {"membership_id": membership_id}
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_club_follower_member_db(
    club_ids: List[str],
    follower: Optional[bool],
    either: bool,
    member: Optional[bool],
    exclude_player_ids: List[str],
):
    """
    Retrieve a list of followers from the MongoDB database based on the provided club ID.

    Args:
        club_id (str): The unique identifier for a club.
        follower (bool): If True, return only followers.
        member (bool): If True, return only members.
        exclude_player_ids (List[str]): List of player IDs to exclude from the search.

    Returns:
        list: A list of follower documents from the database.
    """

    try:
        filters: Dict[str, Any] = {
            "club_id": {"$in": club_ids},
        }

        if either and (isinstance(follower, bool) or isinstance(member, bool)):
            filters["$or"] = []

            if isinstance(follower, bool):
                filters["$or"].append({"following": follower})

            if isinstance(member, bool):
                filters["$or"].append(
                    {"membership_id": {"$ne": None} if member else None}
                )

        else:
            if isinstance(follower, bool):
                filters["following"] = follower

            if isinstance(member, bool):
                filters["membership_id"] = {"$ne": None} if member else None

        if exclude_player_ids:
            filters["player_id"] = {"$nin": exclude_player_ids}

        return list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                filters,
                {
                    "_id": 0,
                    "follower_id": {"$toString": "$_id"},
                    "player_id": 1,
                    "following": 1,
                    "membership_id": 1,
                    "club_coin": 1,
                    "followDate": 1,
                    "unfollowDate": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def deduct_player_credits_db(club_id: str, player_id: str, credits: int):
    """
    Deduct credits from a player in the specified club.

    Args:
        club_id (str): The ID of the club.
        player_id (str): The ID of the player.
        credits (int): The number of credits to deduct.

    Returns:
        pymongo.results.UpdateResult: The result of the update operation.
    """
    try:
        follower_doc = mongodb_client[DBInfo.database][CollInfo.followers].find_one(
            {"club_id": club_id, "player_id": player_id, "credit": {"$gt": 0}},
        )

        update_query = {"$inc": {"credit": -credits}}

        if follower_doc and follower_doc.get("credit", 0) <= credits:
            update_query = {"$set": {"credit": 0}}

        return mongodb_client[DBInfo.database][CollInfo.followers].update_one(
            {"club_id": club_id, "player_id": player_id, "credit": {"$gt": 0}},
            update_query,
        )

    except Exception as e:
        utils.raise_non_http_exception(e=e)


async def get_player_credits(club_id: str, player_id: str):
    return mongodb_client[DBInfo.database][CollInfo.followers].find_one(
        {"player_id": player_id, "club_id": club_id}, {"credit"}
    )


async def update_player_credit_db(club_id: str, player_id: str, credit: float):
    """
    Update player credit in the specified club.

    Args:
        club_id (str): The ID of the club.
        player_id (str): The ID of the player.
        credit (float): The number of credits to update.

    Returns:
        pymongo.results.UpdateResult: The result of the update operation.
    """

    try:
        filters: Dict[str, Any] = {
            "club_id": club_id,
            "player_id": player_id,
        }
        current_credits = await get_player_credits(club_id=club_id, player_id=player_id)

        updated_credits = credit
        if current_credits and current_credits.get("credit"):
            updated_credits += current_credits.get("credit")

        update_query = {"$set": {"credit": updated_credits}}
        if credit < 0:
            filters["credit"] = {"$gte": abs(credit)}

        return mongodb_client[DBInfo.database][CollInfo.followers].update_one(
            filters, update_query
        )

    except Exception as e:
        utils.raise_exception(e=e)
