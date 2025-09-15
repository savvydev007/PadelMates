from typing import List, Optional

from bson.objectid import ObjectId

import utils
from CONSTANTS import (
    CLUB_SPORT_TYPES,
    DISCOUNT_ACTIVITY_TYPE,
    DISCOUNT_ACTIVITY_TYPE_MULTISPORT,
    CollInfo,
    DBInfo,
)

from .mongo_connect import mongodb_client


async def get_player_membership_discount_infos_db(
    membership_ids: List[str],
    activity_type: DISCOUNT_ACTIVITY_TYPE,
    start_datetime: int,
    # end_datetime: int,
):
    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.memberships].find(
                {
                    "_id": {
                        "$in": [
                            ObjectId(membership_id) for membership_id in membership_ids
                        ]
                    },
                    "discount": {"$gt": 0, "$lte": 100},
                    f"discount_validity.{activity_type}.status": True,
                    "start_date": {"$lte": start_datetime},
                    "end_date": {"$gte": start_datetime},
                },
                {
                    "_id": 0,
                    "membership_id": {"$toString": "$_id"},
                    "discount": 1,
                    f"discount_validity.{activity_type}": 1,
                },
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_membership_discount_infos_multisport_db(
    membership_ids: List[str],
    activity_type: DISCOUNT_ACTIVITY_TYPE,
    start_datetime: int,
    end_datetime: int,
    sport_type: Optional[CLUB_SPORT_TYPES] = "PADEL",
):
    try:
        activity_type_upper = DISCOUNT_ACTIVITY_TYPE_MULTISPORT[activity_type]
        pipeline = [
            {
                "$match": {
                    "_id": {
                        "$in": [
                            ObjectId(membership_id) for membership_id in membership_ids
                        ]
                    },
                    "start_date": {"$lte": start_datetime},
                    "$or": [{"end_date": {"$gte": end_datetime}}, {"end_date": None}],
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "membership_id": {"$toString": "$_id"},
                    "discount": 1,
                    f"discount_validity.{activity_type}": 1,
                    "sport_activity_discount": {
                        "$cond": [
                            {"$isArray": "$sports"},
                            {
                                "$let": {
                                    "vars": {
                                        "matching_sport": {
                                            "$arrayElemAt": [
                                                {
                                                    "$filter": {
                                                        "input": "$sports",
                                                        "cond": {
                                                            "$eq": [
                                                                "$$this.sport_type",
                                                                sport_type,
                                                            ]
                                                        },
                                                    }
                                                },
                                                0,
                                            ]
                                        }
                                    },
                                    "in": {
                                        "$cond": [
                                            {"$ne": ["$$matching_sport", None]},
                                            {
                                                "$arrayElemAt": [
                                                    {
                                                        "$filter": {
                                                            "input": "$$matching_sport.activities",
                                                            "cond": {
                                                                "$eq": [
                                                                    "$$this.activity_type",
                                                                    activity_type_upper,
                                                                ]
                                                            },
                                                        }
                                                    },
                                                    0,
                                                ]
                                            },
                                            None,
                                        ]
                                    },
                                }
                            },
                            None,
                        ]
                    },
                }
            },
        ]

        result = list(
            mongodb_client[DBInfo.database][CollInfo.memberships].aggregate(pipeline)
        )
        discount_validity = []
        for item in result:
            if item.get("sport_activity_discount", None) is not None:
                discount_validity.append(
                    {
                        "discount": item["sport_activity_discount"][
                            "discount_percentage"
                        ],
                        "discount_validity": {
                            activity_type: {
                                "status": item["sport_activity_discount"].get(
                                    "status", False
                                ),
                                "slot_id": item["sport_activity_discount"].get(
                                    "slot_id", None
                                ),
                            }
                        },
                        "membership_id": item["membership_id"],
                    }
                )
            elif (
                sport_type == "PADEL"
            ):  # Only get previous discount info for PADEL sport type
                discount_validity.append(
                    {
                        "discount": item.get("discount", 0),
                        "discount_validity": item.get("discount_validity", None),
                        "membership_id": item["membership_id"],
                    }
                )
            else:
                discount_validity.append(
                    {
                        "discount": 0,
                        "discount_validity": None,
                        "membership_id": item["membership_id"],
                    }
                )
        return discount_validity

    except Exception as e:
        utils.raise_exception(e=e)


async def insert_membership_db(membership_info: dict):
    """Insert membership info into database

    Args:
        membership_info (dict): membership info

    Returns:
        pymongo.results.InsertOneResult: insert result
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.memberships].insert_one(
            membership_info
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_membership_stripe_info(membership_id: str):
    """Get membership stripe info

    Args:
        membership_id (str): membership id

    Returns:
        dict: membership stripe info
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
            {"_id": ObjectId(membership_id)},
            {
                "product_id": 1,
                "price_id": 1,
                "type": 1,
                "period": 1,
                "binding_period": 1,
            },
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_member_future_booking_days_given_sport_type(
    membership_id: str, sport_type: CLUB_SPORT_TYPES
):
    """Get get member future booking days given sport type

    Args:
        membership_id (str): membership id
        sport_type (str): CLUB_SPORT_TYPES = "PADEL", "TENNIS", "BADMINTON", "SQUASH", "PICKLEBALL", "OTHER"

    Returns:
        future_booking_days
    """
    try:
        # Define the MongoDB aggregation pipeline
        pipeline = [
            {
                "$match": {
                    "_id": ObjectId(membership_id),
                    "sports.sport_type": sport_type,
                }
            },
            {"$unwind": "$sports"},
            {
                "$match": {
                    "_id": ObjectId(membership_id),
                    "sports.sport_type": sport_type,
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "member_future_booking_days": "$sports.member_future_booking_days",
                }
            },
        ]

        # Execute the MongoDB aggregation pipeline
        result = list(
            mongodb_client[DBInfo.database][CollInfo.memberships].aggregate(pipeline)  # type: ignore
        )

        assert result not in [None, []], "Membership/Sport type not found."
        return result[0]
    except Exception as e:
        utils.raise_exception(e=e)
