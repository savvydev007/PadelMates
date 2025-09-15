import time
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument

import schemas
import utils
from CONSTANTS import DISCOUNT_STATUS, CollInfo, DBInfo
from database import (
    check_discount_code_exists,
    get_club_id_with_discount_id,
    mongodb_client,
)

from .slot import get_a_slot_from_db


async def get_a_discount_code_from_db(discount_id: str):
    """Get a discount code from the database.

    Args:
        discount_id (str): Discount Code ID

    Returns:
        Dict: A discount code document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.discounts].find_one(
            {"_id": ObjectId(discount_id), "removed": {"$ne": True}}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_discount_codes_from_db(club_id: str):
    """Get all discount codes of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of discount code documents of a club from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.discounts].find(
                {"club_id": club_id, "removed": {"$ne": True}}
            )
        )

        # for discount in discounts:
        #     discount["_id"] = str(discount["_id"])

    except Exception as e:
        utils.raise_exception(e=e)


async def add_discount_code_in_db(
    request_body: schemas.DiscountCode,
):
    """Add a discount code to the database.

    Args:
        request_body (schemas.DiscountCode): Discount Code Schema

    Returns:
        InsertOneResult: A MongoDB InsertOneResult object.
    """

    try:
        assert (
            await check_discount_code_exists(request_body.club_id, request_body.code)
            is None
        ), "Try another code, this code already exists or has been used before"
        return mongodb_client[DBInfo.database][CollInfo.discounts].insert_one(
            request_body.dict()
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def update_discount_code_in_db(
    discount_id: str, request_body: schemas.UpdateDiscountCode
):
    """Update a discount code in the database.

    Args:
        discount_id (str): Discount Code ID
        request_body (schemas.UpdateDiscountCode): Update Discount Code Schema

    Returns:
        Dict: An updated discount code document from the database.
    """

    try:
        if request_body.code:
            club_id = await get_club_id_with_discount_id(discount_id)
            assert club_id is not None, "discount_id does not exist"
            search_discount_id = await check_discount_code_exists(
                club_id["club_id"], request_body.code
            )

            if search_discount_id:
                assert (
                    search_discount_id.get("_id") == discount_id
                ), "Discount code already exists"
        return mongodb_client[DBInfo.database][CollInfo.discounts].find_one_and_update(
            {"_id": ObjectId(discount_id), "removed": {"$ne": True}},
            {"$set": request_body.dict()},
            return_document=ReturnDocument.AFTER,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def remove_discount_code_from_db(discount_id: str):
    """Remove a discount code from the database.

    Args:
        discount_id (str): Discount Code ID

    Returns:
        Dict: THe deleted discount code document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.discounts].find_one_and_update(
            {"_id": ObjectId(discount_id), "removed": {"$ne": True}},
            {"$set": {"removed": True}},
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def is_current_time_within_a_slot(slot_id: str):
    """Checks if the current time is within a slot.

    Args:
        slot_id (str): Slot ID

    Returns:
        bool: True if the current time is within a slot, False otherwise.
    """
    # sourcery skip: assign-if-exp, swap-if-else-branches, swap-if-expression, use-named-expression

    slot = await get_a_slot_from_db(slot_id)

    if slot is None:
        utils.raise_exception(
            message=f"Slot Not Found with id: {slot_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    current_time = datetime.now(timezone.utc)
    day = current_time.strftime("%a")
    slots = slot["slot"]

    # create a list of slots that are active and match the current day
    intervals_to_check = [
        slot for slot in slots if slot["weekday"] == day and slot["status"]
    ]

    if not intervals_to_check:
        return False
    else:
        return await utils.is_current_time_within_a_slot_interval(
            current_time, intervals_to_check
        )


async def is_discount_code_valid(valid_for: dict):
    """Checks if a discount code is valid for booking/matches/tournament/training.

    Args:
        valid_for (dict): Valid For Dictionary

    Returns:
        bool: True if the discount code is valid for a payment, False otherwise.
    """
    if not valid_for["status"]:
        return False
    if valid_for["slot_id"] is not None:
        return await is_current_time_within_a_slot(valid_for["slot_id"])
    else:
        return True


async def check_a_discount_code_in_db(club_id, code):
    """Checks if a discount code can be applied for payment or not

    Args:
        request_body (schemas.CheckDiscountCode): Check Discount Code Schema

    Returns:
        Discount Code Document: A discount code document from the database.
    """

    try:
        discount_document = mongodb_client[DBInfo.database][
            CollInfo.discounts
        ].find_one(
            {
                "club_id": club_id,
                "code": code,
                "status": "Active",
                "start_date": {"$lte": int(time.time() * 1000)},
                "end_date": {"$gte": int(time.time() * 1000)},
                "removed": {"$ne": True},
            }
        )

        assert discount_document is not None, "Discount Code Not Found"
        discount_document["status"] = DISCOUNT_STATUS[discount_document["status"]]

        if not discount_document.get("use_limit"):
            return discount_document

        if discount_document.get("used", 0) < discount_document.get("use_limit"):
            return discount_document

        discount_document["status"] = False
        return discount_document

    except Exception as e:
        utils.raise_exception(e=e)
