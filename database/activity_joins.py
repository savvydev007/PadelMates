from typing import Any, Dict, List, Optional

from bson import ObjectId
from pymongo import ReturnDocument

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def insert_players_to_activity_joins_db(
    activity_joins_doc_list: List[Dict[str, str]]
):
    """Get activity records of a player from database

    Args:
        player_id (str): player
        activity_type (ACTIVITY_TYPE): activity type

    Returns:
        PyMongo InsertManyResult: result of insert many
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_joins].insert_many(
            activity_joins_doc_list
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def insert_one_players_to_activity_joins_db(activity_joins_doc: Dict[str, str]):
    """insert activity join to database"""
    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_joins].insert_one(
            activity_joins_doc
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_activity_joins_for_removed_players(
    activity_record_id: str, player_ids: List[str], user_id: str
):
    """Update activity joins for removed players

    Args:
        activity_record_id (str): activity record id
        player_ids (List[str]): list of player ids
    """

    try:
        return mongodb_client[DBInfo.database][
            CollInfo.activity_joins
        ].find_one_and_update(
            {
                "activity_record_id": activity_record_id,
                "player_ids": {"$in": player_ids},
                "removed": {"$ne": True},
            },
            {
                "$set": {
                    "game_lead": None,
                    "position": None,
                    # "payment_method": None,
                    # "payment_status": None,
                    "join_request": None,
                    "waiting": None,
                    "invited": None,
                    "removed": True,
                    "removed_by": user_id,
                    "updatedAt": utils.get_current_datetime_in_utc(),
                }
            },
            return_document=ReturnDocument.BEFORE,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_to_remove_activity_joins(
    activity_record_id: str, player_ids: List[str]
):
    """Update to remove activity joins

    Args:
        activity_record_id (str): activity record id
        player_ids (List[str]): list of player ids

    Returns:
        PyMongo UpdateManyResult: result of update many
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_joins].update_many(
            {
                "activity_record_id": activity_record_id,
                "player_ids": {"$in": player_ids},
                "removed": {"$ne": True},
            },
            {
                "$set": {
                    "game_lead": None,
                    "position": None,
                    # "payment_method": None,
                    # "payment_status": None,
                    "join_request": None,
                    "waiting": None,
                    "invited": None,
                    "removed": True,
                    "updatedAt": utils.get_current_datetime_in_utc(),
                }
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_waiting_list_players(activity_record_id: str):
    """Get waiting list players

    Args:
        activity_record_id (str): activity record id

    Returns:
        List[str]: list of player ids
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {
                    "activity_record_id": activity_record_id,
                    "waiting": True,
                    "removed": {"$ne": True},
                },
                {"player_ids": 1},
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_payment_info(activity_record_id: str, player_ids: List[str]):
    try:
        player_payment_infos = list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {
                    "activity_record_id": activity_record_id,
                    "player_ids": {"$in": player_ids},
                },
                {"player_ids": 1, "payment_status": 1},
            )
        )

        return {
            player["player_ids"][0]: (
                player["payment_status"]
                in [
                    "PAYMENT_SUCCESS",
                    "PAYMENT_HOLD",
                ]
            )
            for player in player_payment_infos
        }

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_joins_by_activity_record_id(
    activity_record_id: str,
    show_participants: Optional[bool] = None,
    player_ids: Optional[List[str]] = None,
    show_request_list: Optional[bool] = None,
    show_waiting_list: Optional[bool] = None,
):
    """Get activity joins by activity record id

    Args:
        activity_record_id (str): activity record id
        show_participants (Optional[bool], optional): show_participants. Defaults to None.
        player_ids (Optional[List[str]], optional): player_ids. Defaults to None.
        show_request_list (Optional[bool], optional): show_request_list. Defaults to None.
        show_waiting_list (Optional[bool], optional): show_waiting_list. Defaults to None.

    Returns:
        List[Dict]: list of activity joins

    """

    try:
        filters: Dict[str, Any] = {
            "activity_record_id": activity_record_id,
            "removed": {"$ne": True},
        }

        if show_participants:
            filters["player_ids"] = {"$in": player_ids}
            filters["join_request"] = "ACCEPTED"

        elif show_request_list:
            filters["join_request"] = "PENDING"

        elif show_waiting_list:
            filters["join_request"] = "PENDING"
            filters["waiting"] = True

        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                filters,
                {
                    "_id": 0,
                    "activity_join_id": {"$toString": "$_id"},
                    "player_ids": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_join_participants_db(
    activity_record_id: str,
    player_ids: List[str],
):
    """Get activity participants

    Args:
        activity_record_id (str): activity record id
        player_ids (List[str]): player ids

    Returns:
        List[Dict]: list of activity participants
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {
                    "activity_record_id": activity_record_id,
                    "player_ids": {"$in": player_ids},
                    "join_request": "ACCEPTED",
                    "removed": {"$ne": True},
                },
                {
                    "_id": 0,
                    "activity_join_id": {"$toString": "$_id"},
                    "player_ids": 1,
                    "arrived": 1,
                    "amount": 1,
                    "fully_paid": 1,
                    "invited": 1,
                    "join_request": 1,
                    "payment_status": 1,
                    "position": 1,
                    "waiting": 1,
                    "payment_service": 1,
                    "description": 1,
                    "payment_info": 1,
                    "offline_receipt_url": 1,
                    "combined_receipt_url": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_join_request_list_db(activity_record_id: str, is_team: bool):
    """Get activity join request list

    Args:
        activity_record_id (str): activity record id

    Returns:
        List[Dict]: list of activity join request
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {
                    "activity_record_id": activity_record_id,
                    "player_ids": {"$size": 2 if is_team else 1},
                    "join_request": "PENDING",
                    "removed": {"$ne": True},
                    "waiting": {"$ne": True},
                },
                {
                    "_id": 0,
                    "activity_join_id": {"$toString": "$_id"},
                    "player_ids": 1,
                    "arrived": 1,
                    "invited": 1,
                    "join_request": 1,
                    "payment_status": 1,
                    "position": 1,
                    "waiting": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_join_waiting_list_db(activity_record_id: str):
    """Get activity join waiting list

    Args:
        activity_record_id (str): activity record id

    Returns:
        List[Dict]: list of activity join waiting list
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {
                    "activity_record_id": activity_record_id,
                    # "join_request": {"$nin": ["ACCEPTED", "PENDING"]},
                    "removed": {"$ne": True},
                    "waiting": True,
                },
                {
                    "_id": 0,
                    "activity_join_id": {"$toString": "$_id"},
                    "player_ids": 1,
                    "arrived": 1,
                    "invited": 1,
                    "join_request": 1,
                    "payment_status": 1,
                    "position": 1,
                    "waiting": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_activity_join_db(
    activity_join_id: str, club_id: str, update_dict: Dict
):
    """Update participant activity join doc

    Args:
        activity_join_id: str
        club_id: str
        update_dict: Dict

    Returns:
        mongodb doc
    """
    try:
        return mongodb_client[DBInfo.database][
            CollInfo.activity_joins
        ].find_one_and_update(
            {
                "_id": ObjectId(activity_join_id),
                "club_id": club_id,
            },
            {
                "$set": update_dict,
            },
            {
                "_id": 1,
                "activity_record_id": 1,
                "payment_info": 1,
                "player_ids": 1,
                "activity": 1,
                "activity_id": 1,
                "fully_paid": 1,
            },
            return_document=ReturnDocument.BEFORE,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def updated_activity_joins_deleted_by_player(
    activity_record_id: str, player_id: str
):
    """Update activity joins deleted by player

    Args:
        activity_record_id (str): activity record id

    Returns:
        PyMongo UpdateManyResult: result of update many
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_joins].update_many(
            {
                "activity_record_id": activity_record_id,
                "player_ids": {"$in": [player_id]},
                "payment_status": {
                    "$in": [
                        "PAYMENT_SUCCESS",
                        "PAYMENT_HOLD",
                    ]
                },
            },
            {
                "$set": {
                    "payment_status": "REFUND_SUCCESS",
                    "removed": True,
                    "updatedAt": utils.get_current_datetime_in_utc(),
                }
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_join_price_given_id(activity_ids, player_id):
    """Get price from Activity Join given firebase id

    Args:
       activity_ids: List[str]
       player_id: List[str]

    Returns:
        List[Dict[str, Any]]
    """
    return list(
        mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
            {
                "activity_id": {"$in": activity_ids},
                "player_ids": {"$in": player_id},
                "removed": False,
            },
            {"_id": 0, "activity_id": 1, "amount": 1},
        )
    )


async def get_activity_join_price_given_name(activity_ids, name):
    """Get price from Activity Join given name(regex)

    Args:
       activity_ids: List[str]
       player_id: List[str]

    Returns:
        List[Dict[str, Any]]
    """
    return list(
        mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
            {
                "activity_id": {"$in": activity_ids},
                "player_ids": {"$elemMatch": {"$regex": name}},
                "removed": False,
            },
            {"_id": 0, "activity_id": 1, "amount": 1},
        )
    )


async def get_activity_join_list(id_list):
    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {"_id": {"$in": id_list}}
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_join_given_join_id(activity_join_id: str):
    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_joins].find_one(
            {"_id": ObjectId(activity_join_id), "removed": {"$ne": True}}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_join_doc_for_record_and_payment_status(activity_record_id: str):
    """Get join docs of players who have not been removed but did not pay fully yet."""
    return list(
        mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
            {
                "activity_record_id": activity_record_id,
                "join_request": "ACCEPTED",
                "removed": {"$ne": True},
                "$and": [
                    {"payment_status": {"$nin": ["PAYMENT_SUCCESS", "PAYMENT_HOLD"]}},
                    {"fully_paid": False},
                ],
                # "fully_paid": {"$ne": True},
            },
            {
                "_id": 0,
                "activity_join_id": {"$toString": "$_id"},
                "player_ids": 1,
            },
        )
    )


async def get_activity_join_payment_info(activity_join_id: str):
    """Get payment info from join doc"""
    try:
        return mongodb_client[DBInfo.database][CollInfo.activity_joins].find_one(
            {"_id": ObjectId(activity_join_id)}, {"payment_info": 1}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_fully_paid_info_db(activity_record_ids: List[str]):
    """Get fully paid info from join doc

    Args:
        activity_record_ids (List[str]): activity record ids

    Returns:
        Dict: fully paid info - activity_record_id: to fully paid or not
    """

    try:
        activity_join_docs = list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].aggregate(
                [
                    {
                        "$match": {
                            "activity_record_id": {"$in": activity_record_ids},
                            "join_request": "ACCEPTED",
                            "removed": {"$ne": True},
                            "waiting": {"$ne": True},
                        }
                    },
                    # {
                    #     "$group": {
                    #         "_id": "$activity_record_id",
                    #         # fully_paid: True if all activity joins have fully_paid true or
                    #         # fully_payment_success: True if any of the activity joins payment_status is PAYMENT_SUCCESS or PAYMENT_HOLD
                    #         "full_paids": {"$addToSet": "$fully_paid"},
                    #         "full_payments": {"$addToSet": "$payment_status"},
                    #     }
                    # },
                    # {
                    #     "$project": {
                    #         "_id": 0,
                    #         "activity_record_id": "$_id",
                    #         "full_paids": {"$allElementsTrue": "$full_paids"},
                    #         "full_payments": 1,
                    #     }
                    # },
                    {
                        "$group": {
                            "_id": "$activity_record_id",
                            "join_docs": {"$addToSet": "$_id"},
                            # fully_paid: True if all activity joins have fully_paid true or
                            # fully_payment_success: True if any of the activity joins payment_status is PAYMENT_SUCCESS or PAYMENT_HOLD
                            "full_paids": {
                                "$push": {
                                    "$cond": [
                                        {
                                            "$or": [
                                                {"$eq": ["$fully_paid", True]},
                                                {
                                                    "$in": [
                                                        "$payment_status",
                                                        [
                                                            "PAYMENT_SUCCESS",
                                                            "PAYMENT_HOLD",
                                                        ],
                                                    ]
                                                },
                                            ]
                                        },
                                        True,
                                        False,
                                    ]
                                }
                            },
                        }
                    },
                    {
                        "$project": {
                            "_id": 0,
                            "activity_record_id": "$_id",
                            "join_docs": 1,
                            "full_paids": {"$allElementsTrue": "$full_paids"},
                        }
                    },
                ]
            )
        )
        return {
            join_doc["activity_record_id"]: join_doc["full_paids"]
            for join_doc in activity_join_docs
        }
    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_joins_info_list_of_activity_db(activity_record_id: str):
    """Get activity join list of an activity record

    Args:
        activity_record_id (str): activity record id

    Returns:
        List[Dict]: list of activity join for activity records
    """
    activity_joins = list(
        mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
            {
                "activity_record_id": activity_record_id,
                "removed": False,
            }
        )
    )
    return activity_joins
