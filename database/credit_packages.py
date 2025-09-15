from typing import Any, Dict

from bson import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


# Function to retrieve all credit packages for a specific club
async def get_all_credit_packages_db(club_id: str):
    """
    Retrieve all credit packages associated with a specific club.

    Args:
        club_id (str): Identifier of the club.

    Returns:
        list: A list of credit packages for the club.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.club_credit_packages].find(
                {"club_id": club_id, "removed": {"$ne": True}},
                {
                    "_id": 1,  # "credit_package_id": 1
                    "credit_package_id": {"$toString": "$_id"},  # Convert _id to string
                    "club_id": 1,
                    "title": 1,
                    "period": 1,
                    "information": 1,
                    "usp": 1,
                    "price": 1,
                    "credit": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


# Function to retrieve information about a specific credit package
async def get_credit_package_db(credit_package_id: str):
    """
    Retrieve information about a specific credit package.

    Args:
        credit_package_id (str): Identifier of the credit package.

    Returns:
        Optional[dict]: Information about the credit package.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.club_credit_packages].find_one(
            {"_id": ObjectId(credit_package_id)},
            {
                "_id": 1,  # "credit_package_id": 1
                "credit_package_id": {"$toString": "$_id"},  # Convert _id to string
                "club_id": 1,
                "title": 1,
                "period": 1,
                "information": 1,
                "usp": 1,
                "price": 1,
                "credit": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


# Function to create a new credit package for a club
async def create_credit_package_db(credit_package_dict: Dict[str, Any]):
    """
    Create a new credit package for a club.

    Args:
        credit_package_dict (dict): Credit package information.

    Returns:
        Optional[pymongo.results.InsertOneResult]: Information about the created credit package.
    """

    try:
        return mongodb_client[DBInfo.database][
            CollInfo.club_credit_packages
        ].insert_one(credit_package_dict)

    except Exception as e:
        utils.raise_exception(e=e)


# Function to update an existing credit package
async def update_credit_package_db(
    credit_package_id: str, credit_package_dict: Dict[str, Any]
):
    """
    Update an existing credit package for a club.

    Args:
        credit_package_dict (str): Info of the credit package to be updated.

    Returns:
        Optional[pymongo.results.UpdateResult]: Information about the updated credit package.
    """

    try:
        return mongodb_client[DBInfo.database][
            CollInfo.club_credit_packages
        ].update_one(
            {
                "_id": ObjectId(credit_package_id),
                "removed": {"$ne": True},
            },
            {"$set": credit_package_dict},
        )

    except Exception as e:
        utils.raise_exception(e=e)


# Function to mark a credit package as removed
async def delete_credit_package_db(credit_package_id: str):
    """
    Mark a credit package as removed.

    Args:
        credit_package_id (str): Identifier of the credit package to be marked as removed.

    Returns:
        Optional[pymongo.results.UpdateResult]: Information about the updated credit package.
    """

    try:
        return mongodb_client[DBInfo.database][
            CollInfo.club_credit_packages
        ].update_one(
            {
                "_id": ObjectId(credit_package_id),
                "removed": {"$ne": True},
            },
            {"$set": {"removed": True}},
        )

    except Exception as e:
        utils.raise_exception(e=e)
