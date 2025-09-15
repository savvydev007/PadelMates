from typing import List

from bson import ObjectId
from pymongo import ReturnDocument

import database
import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def get_all_courts_from_db(club_id: str):
    """Get all courts of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of Court documents of a club from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {"club_id": club_id, "removed": {"$ne": True}}
            )
        )
        # for court in courts:
        #     court["_id"] = str(court["_id"])

    except Exception as e:
        utils.raise_exception(e=e)


async def get_a_court_from_db(court_id: str):
    """Get a court from the database.

    Args:
        court_id (str): Court ID

    Returns:
        Dict: A Court document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.courts].find_one(
            {"_id": ObjectId(court_id)}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_a_court_from_ids_db(court_ids: List[str]):
    """Get a court from the database.

    Args:
        court_ids List[str]: Court IDs

    Returns:
        Dict: List of Court documents from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {"_id": {"$in": [ObjectId(court_id) for court_id in court_ids]}}
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def add_court_in_db(
    request_body: schemas.Court,
    logged_in_user=None,
):
    """Add a Court to the database.

    Args:
        request_body (schemas.Court): Court Schema

    Returns:
        InsertOneResult: A MongoDB InsertOneResult object.
    """
    try:
        doc = mongodb_client[DBInfo.database][CollInfo.courts].insert_one(
            request_body.dict()
        )

        dict_request_body = request_body.dict()
        # Fetch user details from the database
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        # Update before and after
        update_detail = {
            "before": None,
            "after": dict_request_body,
        }

        inserted_id = str(doc.inserted_id)
        club_id = dict_request_body.get("club_id", "NO_CLUB_ID")
        court_name = dict_request_body.get("name", "NO_NAME")

        # Add event logs
        await internal.create_event_log_doc_from_activity_record_doc(
            club_id=club_id,
            event_type="COURT_ADD",
            source_title=court_name,
            source_id=inserted_id,
            source_type="Court",
            source_sub_type="",
            logged_in_user=logged_in_user,
            user_details=user_details,
            update_detail=update_detail,  # type: ignore
            description=f"Court Created for {club_id} with name {court_name} and ID {inserted_id}.",
            impacted_users_detail=[],  # type: ignore
        )
        return doc
    except Exception as e:
        utils.raise_exception(e=e)


async def update_court_in_db(
    court_id: str, request_body: schemas.UpdateCourt, logged_in_user=None
):
    """Update a Court in the database.

    Args:
        court_id (str): Court ID
        request_body (schemas.UpdateCourt): Update Court Schema

    Returns:
        Dict: An updated Court document from the database.
    """

    try:
        doc = mongodb_client[DBInfo.database][CollInfo.courts].find_one_and_update(
            {"_id": ObjectId(court_id), "removed": {"$ne": True}},
            {"$set": request_body.dict(exclude_none=True)},
            return_document=ReturnDocument.BEFORE,
        )

        dict_request_body = request_body.dict()
        # Fetch user details from the database
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        # Update before and after
        update_detail = {
            "before": doc,
            "after": dict_request_body,
        }

        club_id = doc.get("club_id", "NO_CLUB_ID")
        court_name = dict_request_body.get("name", "NO_NAME")

        # Add event logs
        await internal.create_event_log_doc_from_activity_record_doc(
            club_id=club_id,
            event_type="COURT_UPDATE",
            source_title=court_name,
            source_id=court_id,
            source_type="Court",
            source_sub_type="",
            logged_in_user=logged_in_user,
            user_details=user_details,
            update_detail=update_detail,  # type: ignore
            description=f"Court Updated for {club_id} with name {court_name} and ID {court_id}.",
            impacted_users_detail=[],  # type: ignore
        )
        return doc
    except Exception as e:
        utils.raise_exception(e=e)


async def remove_court_from_db(court_id: str, logged_in_user=None):
    """
    Remove a court and its associated future activity records from the database.

    Args:
        court_id (str): The ID of the court to be removed.

    Returns:
        Tuple: A tuple containing the removed court document and a list of future activity records.
               If the court is not found, both elements of the tuple are set to None.

    Raises:
        Exception: If an error occurs during the database operation.
    """

    try:
        # If there are no future activities, delete the court from the database.
        doc = mongodb_client[DBInfo.database][CollInfo.courts].find_one_and_update(
            {"_id": ObjectId(court_id), "removed": {"$ne": True}},
            {"$set": {"removed": True}},
            return_document=ReturnDocument.BEFORE,
        )

        # Fetch user details from the database
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        # Update before and after
        update_detail = {
            "before": doc,
            "after": doc.copy(),
        }
        update_detail["after"]["removed"] = True

        club_id = doc.get("club_id", "NO_CLUB_ID")
        court_name = doc.get("name", "NO_NAME")

        # Add event logs
        await internal.create_event_log_doc_from_activity_record_doc(
            club_id=club_id,
            event_type="COURT_DELETE",
            source_title=court_name,
            source_id=court_id,
            source_type="Court",
            source_sub_type="",
            logged_in_user=logged_in_user,
            user_details=user_details,
            update_detail=update_detail,  # type: ignore
            description=f"Court Updated for {club_id} with name {court_name} and ID {court_id}.",
            impacted_users_detail=[],  # type: ignore
        )
        return doc

    except Exception as e:
        utils.raise_exception(e=e)
