from typing import Any, Dict, List

import pymongo

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_one_price_from_db(
    club_id: str, price_list_id: str, court_id: str, slot_id: str
):
    """Get a price from a price list.

    Args:
        price_id (str): Price

    Returns:
        int: A price from a price list or 0 if not found.
    """

    try:
        price = mongodb_client[DBInfo.database][CollInfo.prices].find_one(
            {
                "club_id": club_id,
                "price_list_id": price_list_id,
                "court_id": court_id,
                "slot_id": slot_id,
            },
            {"_id": 0, "price": 1, "amount": 1},
        )

        return price["price"] if price else 0

    except Exception as e:
        utils.raise_exception(e=e)


async def update_or_insert_price_db(price_dict: Dict[str, Any]):
    """Update a price in the database.

    Args:
        price_dict (Dict[str, Any]): Price dictionary.
            club_id (str): Club ID
            price_list_id (str): Price List ID
            court_id (str): Court ID
            slot_id (str): Slot ID
            price (int): Price
            amount (int): Amount

    Returns:
        pymongo.results.UpdateResult: Result of the update operation.
    """

    try:
        original_document = mongodb_client[DBInfo.database][
            CollInfo.prices
        ].find_one_and_update(
            {
                "club_id": price_dict["club_id"],
                "price_list_id": price_dict["price_list_id"],
                "court_id": price_dict["court_id"],
                "slot_id": price_dict["slot_id"],
            },
            {
                "$set": {
                    "price": price_dict["price"],
                    "amount": price_dict["amount"],
                    "interval_prices": price_dict["interval_prices"],
                }
            },
            upsert=True,
            return_document=pymongo.ReturnDocument.BEFORE,
        )

        # Return ID of the inserted document
        if original_document is None:
            new_document = mongodb_client[DBInfo.database][CollInfo.prices].find_one(
                {
                    "club_id": price_dict["club_id"],
                    "price_list_id": price_dict["price_list_id"],
                    "court_id": price_dict["court_id"],
                    "slot_id": price_dict["slot_id"],
                },
                {"_id": 1},
            )
            if new_document:
                return {"inserted_id": new_document["_id"]}
        return original_document
    except Exception as e:
        utils.raise_exception(e=e)


async def get_single_price_from_db(price_dict: Dict[str, Any]):
    """Get a price from the database.

    Args:
        price_dict (Dict[str, Any]): Price dictionary.
            club_id (str): Club ID
            price_list_id (str): Price List ID
            court_id (str): Court ID
            slot_id (str): Slot ID

    Returns:
        Dict[str, Any]: A price from the database.
    """

    try:
        price_doc = mongodb_client[DBInfo.database][CollInfo.prices].find_one(
            {
                "club_id": price_dict["club_id"],
                "price_list_id": price_dict["price_list_id"],
                "court_id": price_dict["court_id"],
                "slot_id": price_dict["slot_id"],
            },
            {"_id": 0, "slot_id": 1, "price": 1, "amount": 1, "interval_prices": 1},
        )
        return price_doc

    except Exception as e:
        utils.raise_exception(e=e)


async def get_prices_for_courts_ids_db(
    club_id: str, court_ids: List[str], price_list_id: str
):
    """
    Retrieve prices for specified courts from the database.

    Args:
        club_id (str): Unique identifier for the club.
        court_ids (List[str]): List of court identifiers.
        price_list_id (str): Unique identifier for the price list.

    Returns:
        List[dict]: List of price documents for the specified courts and price list.
    """

    try:
        # Query the database to find prices for specified courts, club, and price list
        return list(
            mongodb_client[DBInfo.database][CollInfo.prices].find(
                {
                    "club_id": club_id,
                    "price_list_id": price_list_id,
                    "court_id": {"$in": court_ids},
                    "interval_prices.price": {"$gt": 0},
                }
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)
