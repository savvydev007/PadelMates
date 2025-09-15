from typing import List, Optional

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_transaction_info(transaction_id: str):
    """Get transaction name and photo by transaction id.

    Args:
        transaction_id (str): transaction id.

    Returns:
        Dict[str, str]: transaction name and photo.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.transactions].find_one(
            {"_id": ObjectId(transaction_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_transaction_info_by_source_id(
    source_id: str, user_mongo_id: str, status: Optional[str] = None
):
    """Get transaction info by source id/activity_records_id.

    Args:
        source_id (str): source id.
        user_mongo_id (str): user id
        status: payment status
    Returns:
        Dict[str, Any]: transaction info.

    """
    try:
        filter = {"sourceId": source_id, "userId": user_mongo_id}
        if status:
            filter["status"] = status
        transaction_info = mongodb_client[DBInfo.database][
            CollInfo.transactions
        ].find_one(filter)

        if transaction_info:
            transaction_info["_id"] = str(transaction_info["_id"])

        return transaction_info

    except Exception as e:
        utils.raise_exception(e=e)


async def update_transaction_info(
    transaction_id: str, source_id: str, activity_id: str
):
    try:
        return mongodb_client[DBInfo.database][CollInfo.transactions].update_one(
            {"_id": ObjectId(transaction_id)},
            {"$set": {"sourceId": source_id, "activityId": activity_id}},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_transaction_payment_status(
    source_id: str, user_mongo_id: str, payment_status: str
):
    """Update transaction payment status by source id/activity_records_id.

    Args:
        source_id (str): source id.
        payment_status (str): payment status.

    Returns:
        pymongo.results.UpdateResult: update result.
    """

    try:
        mongodb_client[DBInfo.database][CollInfo.transactions].update_one(
            {"sourceId": source_id, "userId": user_mongo_id},
            {"$set": {"status": payment_status}},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_transaction_docs_by_source_id_db(source_id: str):
    """Get transaction docs by source id

    Args:
        source_id (str): source id.

    Returns:
        List[Dict[str, Any]]: transaction docs.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.transactions].find(
                {
                    "sourceId": source_id,
                    "amount": {"$gt": 0},
                    "paymentType": "PAYMENT",
                    "status": {
                        "$in": [
                            "PAYMENT_SUCCESS",
                            "PAYMENT_HOLD",
                        ]
                    },
                },
                {
                    "_id": {"$toString": "$_id"},
                    "clubId": 1,
                    "userId": 1,
                    "activity_type": "$sourceType",
                    "amount": 1,
                    "creditUsed": 1,
                    "currency": 1,
                    "stripeChargedId": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_transaction_info_of_credit_package(transaction_id: str, source_id: str):
    """
    Retrieve information about a credit package transaction.

    Args:
        transaction_id (str): Identifier of the transaction.
        source_id (str): Identifier of the source (credit package).

    Returns:
        dict or None: Information about the credit package transaction or None if not found.
    """
    try:
        # Query the transactions collection in the database
        return mongodb_client[DBInfo.database][CollInfo.transactions].find_one(
            {
                "_id": ObjectId(transaction_id),
                "sourceId": source_id,
                "sourceType": "CREDIT_PACKAGE",
            }
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_transaction_docs_by_source_id_list_db(source_ids: List[str]):
    """Get transaction docs by source id

    Args:
        source_ids (list): source id list

    Returns:
        List[Dict[str, Any]]: transaction docs.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.transactions].find(
                {
                    "sourceId": {"$in": source_ids},
                    "amount": {"$gt": 0},
                    "paymentType": "PAYMENT",
                    "status": "PAYMENT_SUCCESS",
                },
                {
                    "_id": {"$toString": "$_id"},
                    "clubId": 1,
                    "userId": 1,
                    "activity_type": "$sourceType",
                    "amount": 1,
                    "creditUsed": 1,
                    "currency": 1,
                    "stripeChargedId": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def check_fully_paid_book_court_kuwait(activity_record_ids: List[Optional[str]]):
    if activity_record_ids == []:
        return []

    result = list(
        mongodb_client[DBInfo.database][CollInfo.transactions].aggregate(
            [
                {
                    "$match": {
                        "sourceId": {"$in": activity_record_ids},
                        "credit_history": {"$exists": False},
                    }
                },
                {
                    "$lookup": {
                        "from": "splitpaymenttrackers",
                        "let": {"transactionId": {"$toString": "$_id"}},
                        "pipeline": [
                            {
                                "$match": {
                                    "$expr": {
                                        "$eq": ["$transactionId", "$$transactionId"]
                                    }
                                }
                            }
                        ],
                        "as": "splitpayment",
                    }
                },
                {
                    "$match": {
                        "splitpayment": {"$exists": True, "$ne": []},
                        "splitpayment.clubCountry": "Kuwait",
                    }
                },
                {"$unwind": "$splitpayment"},
                {
                    "$addFields": {
                        "playerCount": {
                            "$cond": {
                                "if": {
                                    "$or": [
                                        {
                                            "$and": [
                                                {
                                                    "$eq": [
                                                        "$splitpayment.courtType",
                                                        "single",
                                                    ]
                                                },
                                                {
                                                    "$eq": [
                                                        {
                                                            "$size": "$splitpayment.players"
                                                        },
                                                        1,
                                                    ]
                                                },
                                            ]
                                        },
                                        {
                                            "$and": [
                                                {
                                                    "$eq": [
                                                        "$splitpayment.courtType",
                                                        "double",
                                                    ]
                                                },
                                                {
                                                    "$eq": [
                                                        {
                                                            "$size": "$splitpayment.players"
                                                        },
                                                        3,
                                                    ]
                                                },
                                            ]
                                        },
                                    ]
                                },
                                "then": True,
                                "else": False,
                            }
                        },
                    }
                },
                {
                    "$project": {
                        "_id": 0,
                        "sourceId": 1,
                        "playerCount": 1,
                        "courtType": "$splitpayment.courtType",
                    }
                },
            ]
        )
    )
    return {item["sourceId"]: item for item in result}


async def get_is_for_split_status_from_source_id_list(
    activity_record_ids: List[str],
):
    if activity_record_ids == []:
        return {}

    result = list(
        mongodb_client[DBInfo.database][CollInfo.transactions].find(
            {"sourceId": {"$in": activity_record_ids}},
            {"_id": 0, "sourceId": 1, "isForSplit": 1},
        )
    )

    split_info = {item["sourceId"]: item.get("isForSplit", None) for item in result}
    return {
        item: split_info[item] if item in split_info else None
        for item in activity_record_ids
    }
