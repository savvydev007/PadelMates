from typing import Dict, List

from bson import Decimal128, ObjectId
from pymongo import ReturnDocument

import database
import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def get_all_prices_from_db(club_id: str, price_list_id: str):
    """Get all prices of a club from the database.

    Args:
        club_id (str): Club ID
        price_list_id (str): Price List ID

    Returns:
        List: A list of Price documents of a club from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.prices].find(
                {"club_id": club_id, "price_list_id": price_list_id}
            )
        )
        # for price in prices:
        #     price["_id"] = str(price["_id"])

    except Exception as e:
        utils.raise_exception(e=e)


async def get_multiple_prices_from_db(club_id: str, price_list_id: str):
    # sourcery skip: use-named-expression
    """Get all prices of a club from the database.

    Args:
        club_id (str): Club ID
        price_list_id (str): Price List ID

    Returns:
        List: A list of Price documents of a club from the database.
    """

    try:
        court_infos = await database.get_all_court_ids_and_court_name(club_id)

        if not court_infos:
            return []

        slots = await database.get_price_list_id_slot_ids_db(price_list_id)
        if not slots or not slots.get("slot_ids"):
            return []

        for court_info in court_infos:
            court_info["slots"] = []

            if slots.get("slot_ids"):
                for slot_id in slots.get("slot_ids"):
                    price_doc = await database.get_single_price_from_db(
                        price_dict={
                            "club_id": club_id,
                            "price_list_id": price_list_id,
                            "court_id": court_info["court_id"],
                            "slot_id": slots["slot_ids"][slot_id],
                        }
                    )

                    interval_prices = []
                    if price_doc is not None:
                        # Extract slot durations from court_info
                        slot_durations = set(court_info["slot_duration"])
                        # Get interval_prices from price_doc or default to an empty list if it doesn't exist
                        interval_prices = price_doc.get("interval_prices", [])

                        interval_prices_dict: Dict[str, int] = {
                            interval_price["duration"]: interval_price.get("price", 0)
                            for interval_price in interval_prices
                        }
                        # Filter interval prices to include only those that exist in slot_duration
                        filtered_interval_prices = [
                            {
                                "duration": duration,
                                "price": interval_prices_dict[duration],
                            }
                            for duration in slot_durations
                            if duration in interval_prices_dict
                        ]

                        # Append any missing durations from slot_duration with default price 0
                        for duration in slot_durations:
                            if duration not in interval_prices_dict:
                                filtered_interval_prices.append(
                                    {"duration": duration, "price": 0}
                                )

                        # Append the slot information to court_info["slots"]
                        court_info["slots"].append(
                            {
                                "slot_id": price_doc["slot_id"],
                                "price": price_doc.get("price", 0.0),
                                "amount": price_doc.get("amount", 0.0),
                                "interval_prices": filtered_interval_prices,  # Assign directly
                            }
                        )
                    else:
                        # Extract slot durations from court_info
                        slot_durations = set(court_info["slot_duration"])
                        # Create a dictionary to store interval_prices with durations as keys
                        interval_prices_dicts: Dict[str, int] = {
                            interval_price["duration"]: interval_price.get("price", 0)
                            for interval_price in interval_prices
                        }
                        # Filter interval prices to include only those that exist in slot_duration
                        filtered_interval_prices = [
                            {
                                "duration": duration,
                                "price": interval_prices_dicts[duration],
                            }
                            for duration in slot_durations
                            if duration in interval_prices_dicts
                        ]
                        # Append any missing durations from slot_duration with default price 0
                        for duration in slot_durations:
                            if duration not in interval_prices_dicts:
                                filtered_interval_prices.append(
                                    {"duration": duration, "price": 0}
                                )
                        # Append the slot information to court_info["slots"]
                        court_info["slots"].append(
                            {
                                "slot_id": slots["slot_ids"][slot_id],
                                "price": 0,
                                "amount": 0,
                                "interval_prices": filtered_interval_prices,  # Assign directly
                            }
                        )

        for court_info in court_infos:
            for slots in court_info.get("slots", []):
                # Filter out invalid interval prices
                slots["interval_prices"] = [
                    interval_price
                    for interval_price in slots.get("interval_prices", [])
                    if (
                        isinstance(interval_price["duration"], int)
                        and (
                            interval_price["price"] is None
                            or isinstance(interval_price["price"], (int, float))
                        )
                    )
                ]

        return court_infos

    except Exception as e:
        utils.raise_exception(e=e)


async def get_a_price_from_db(price_id: str):
    """Get a price from the database.

    Args:
        price_id (str): Price ID

    Returns:
        Dict: A Price document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.prices].find_one(
            {"_id": ObjectId(price_id)}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def add_price_in_db(request_body: schemas.Price):
    """Add a Price to the database.

    Args:
        request_body (schemas.Price): Price Schema

    Returns:
        InsertOneResult: A MongoDB InsertOneResult object.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.prices].insert_one(
            request_body.dict()
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def add_multiple_prices_in_db(
    request_body: schemas.MultiplePriceFrontend, logged_in_user=None
):
    """Add multiple price documents to the database.

    Args:
        request_body (schemas.MultiplePriceFrontend): MultiplePriceFrontend Schema

    Returns:
        InsertManyResult: A MongoDB InsertManyResult object.
    """

    try:
        frontend_request_body_dict = request_body.dict()
        slot_prices_output = []

        for slot_information in frontend_request_body_dict["prices"]:
            for slot_details in slot_information["slots"]:
                interval_prices = [
                    {"duration": int(ip["duration"]), "price": float(ip["price"])}
                    for ip in slot_details["interval_prices"]
                ]

                price_dict = {
                    "club_id": frontend_request_body_dict["club_id"],
                    "price_list_id": frontend_request_body_dict["price_list_id"],
                    "court_id": slot_information["court_id"],
                    "slot_id": slot_details["slot_id"],
                    "price": slot_details["price"],
                    "amount": Decimal128(slot_details["amount"]),
                    "interval_prices": interval_prices,
                }
                slot_prices_output.append(price_dict)

        docs = mongodb_client[DBInfo.database][CollInfo.prices].insert_many(
            slot_prices_output
        )

        # EVENT LOGS
        dict_request_body = request_body.dict()
        # Fetch user details from the database
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        # Update before and after
        update_details = []
        for item in slot_prices_output:
            item["price_doc_id"] = str(item["_id"])
            del item["_id"]
            update_details.append(
                {
                    "before": None,
                    "after": item,
                }
            )

        inserted_ids = docs.inserted_ids
        club_id = dict_request_body.get("club_id", "NO_CLUB_ID")

        # Add event logs
        await internal.create_multiple_event_logs_doc_from_source_ids(
            club_id=club_id,
            event_type="MULTIPLE_PRICE_ADD",
            source_title="",
            source_ids=inserted_ids,
            source_type="Price",
            source_sub_type="",
            logged_in_user=logged_in_user,
            user_details=user_details,
            update_details=update_details,  # type: ignore
            description=f"Multiple prices added for {club_id}.",
            impacted_users_detail=[],  # type: ignore
        )
        return docs

    except Exception as e:
        utils.raise_exception(e=e)


async def update_price_in_db(price_id: str, request_body: schemas.UpdatePrice):
    """Update a Price in the database.

    Args:
        price_id (str): Price ID
        request_body (schemas.UpdatePrice): Update Price Schema

    Returns:
        Dict: An updated Price document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.prices].find_one_and_update(
            {"_id": ObjectId(price_id)},
            {"$set": request_body.dict(exclude_none=True)},
            return_document=ReturnDocument.AFTER,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_multiple_price_in_db(
    request_body: schemas.MultiplePriceFrontend, logged_in_user=None
):
    """Update a Price in the database.

    Args:
        request_body (schemas.MultiplePriceFrontend): Update Price Schema based on MultiplePriceFrontend Schema

    Returns:
        Dict: An updated Price document from the database.
    """

    try:
        frontend_update_request_body_dict = request_body.dict()
        prices = frontend_update_request_body_dict.get("prices")
        assert prices is not None, "prices field not found in request body."

        price_id_list = []
        update_details = []
        club_id = frontend_update_request_body_dict["club_id"]
        price_list_id = frontend_update_request_body_dict["price_list_id"]
        inserted_ids = []
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0],
            user_type=logged_in_user[1]["user_type"],
        )
        for slot_information in frontend_update_request_body_dict["prices"]:
            assert (
                slot_information.get("slots") is not None
            ), "slots field not found in request body."

            for slot_details in slot_information["slots"]:
                update_query_result = await database.update_or_insert_price_db(
                    price_dict={
                        "club_id": club_id,
                        "price_list_id": price_list_id,
                        "court_id": slot_information["court_id"],
                        "slot_id": slot_details["slot_id"],
                        "price": slot_details["price"],
                        "amount": Decimal128(slot_details["amount"]),
                        "interval_prices": slot_details.get(
                            "interval_prices", [{"duration": 60, "price": 0}]
                        ),
                    }
                )
                if update_query_result and update_query_result.get("inserted_id"):
                    price_id = update_query_result["inserted_id"]
                    update_query_result = None
                    price_id_list.append(str(price_id))
                else:
                    price_id = update_query_result["_id"]
                    price_id_list.append(str(update_query_result["_id"]))
                    del update_query_result["_id"]
                    # Update before and after
                update_details.append(
                    {
                        "before": update_query_result,
                        "after": {
                            "price_doc_id": price_id,
                            "club_id": club_id,
                            "price_list_id": frontend_update_request_body_dict[
                                "price_list_id"
                            ],
                            "court_id": slot_information["court_id"],
                            "slot_id": slot_details["slot_id"],
                            "price": slot_details["price"],
                            "amount": Decimal128(slot_details["amount"]),
                        },
                    }
                )
                inserted_ids = price_id_list
            if price_id_list:
                # Add event logs
                await internal.create_multiple_event_logs_doc_from_source_ids(
                    club_id=club_id,
                    event_type="MULTIPLE_PRICE_UPDATE",
                    source_title="",
                    source_ids=inserted_ids,
                    source_type="Price",
                    source_sub_type="",
                    logged_in_user=logged_in_user,
                    user_details=user_details,
                    update_details=update_details,  # type: ignore
                    description=f"Multiple prices updated for {club_id}.",
                    impacted_users_detail=[],  # type: ignore
                )
        return price_id_list

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_price_from_db(price_id: str):
    """Remove a Price from the database.

    Args:
        price_id (str): Price ID

    Returns:
        Dict: The deleted Price document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.prices].find_one_and_delete(
            {"_id": ObjectId(price_id)}
        )
    except Exception as e:
        utils.raise_exception(e=e)
