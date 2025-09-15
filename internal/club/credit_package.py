from bson import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


# Function to retrieve all credit packages for a specific club
async def get_all_credit_packages(club_id: str):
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
                {"club_id": club_id, "removed": {"$ne": True}}
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


# Function to retrieve information about a specific credit package
async def get_credit_package(credit_package_id: str, club_id: str):
    """
    Retrieve information about a specific credit package.

    Args:
        credit_package_id (str): Identifier of the credit package.
        club_id (str): Identifier of the club.

    Returns:
        dict: Information about the credit package.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.club_credit_packages].find_one(
            {"_id": ObjectId(credit_package_id), "club_id": club_id},
        )

    except Exception as e:
        utils.raise_exception(e=e)


# Function to create a new credit package for a club
async def create_credit_package(credit_package, club_id):
    """
    Create a new credit package for a club.

    Args:
        credit_package (dict): Credit package information.
        club_id (str): Identifier of the club.

    Returns:
        str: The ID of the newly created credit package.
    """
    try:
        credit_package = credit_package.dict()
        credit_package["club_id"] = club_id
        credit_package = mongodb_client[DBInfo.database][
            CollInfo.club_credit_packages
        ].insert_one(credit_package)
        return credit_package.inserted_id
    except Exception as e:
        utils.raise_exception(
            message=f"Credit Package can not be created: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


# Function to update an existing credit package
async def update_credit_package(
    credit_package_id: str, club_id: str, updated_credit_package
):
    """
    Update an existing credit package for a club.

    Args:
        credit_package_id (str): Identifier of the credit package to be updated.
        club_id (str): Identifier of the club.
        updated_credit_package (dict): Updated credit package information.

    Returns:
        dict: A message indicating the successful update and the updated credit package information.
    """
    try:
        updated_credit_package = mongodb_client[DBInfo.database][
            CollInfo.club_credit_packages
        ].update_one(
            {
                "_id": ObjectId(credit_package_id),
                "club_id": club_id,
                "removed": {"$ne": True},
            },
            {"$set": updated_credit_package},
            upsert=False,
        )
        if not updated_credit_package.matched_count:
            return {"message": "No credit package found"}
        return {
            "message": "Credit package updated successfully",
            "_id": credit_package_id,
        }
    except Exception as e:
        utils.raise_exception(
            message=f"Credit Package can not be updated: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


# Function to mark a credit package as removed
async def delete_credit_package(credit_package_id: str, club_id: str):
    """
    Mark a credit package as removed.

    Args:
        credit_package_id (str): Identifier of the credit package to be marked as removed.
        club_id (str): Identifier of the club.

    Returns:
        dict: Information about the removed credit package.
    """
    try:
        credit_package = mongodb_client[DBInfo.database][
            CollInfo.club_credit_packages
        ].update_one(
            {
                "_id": ObjectId(credit_package_id),
                "club_id": club_id,
                "removed": {"$ne": True},
            },
            {"$set": {"removed": True}},
            upsert=False,
        )
        if not credit_package.matched_count:
            return {"message": "No credit package found"}
        return {
            "message": "Credit package deleted successfully",
            "_id": credit_package_id,
        }
    except Exception as e:
        utils.raise_exception(
            message=f"Credit Package can not be deleted: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
