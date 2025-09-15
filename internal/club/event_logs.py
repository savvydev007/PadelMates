from typing import List, Optional

import database
import internal
import schemas
import utils
from schemas import ClubEventLogsSchema, UpdateDetail, UserDetails


async def create_event_logs_for_update_activity(
    activity_records_id, updated_data, club_id, user
):
    activity_record = await internal.get_one_activitydb(activity_records_id)
    update_dict = schemas.UpdateDetail()
    update_dict.before = activity_record
    request_body_dict = updated_data
    update_dict.after = request_body_dict

    # Created event logs
    await internal.create_event_logs_from_activity_record_id(
        club_id=club_id,
        event_type="ACTIVITY_EDIT",
        source_title="Activity update",
        activity_record_id=activity_records_id,
        source_type=activity_record.get("activity_type"),
        source_sub_type="",
        logged_in_user=user,
        update_detail=update_dict,
        description="Activity update",
        impacted_users_detail=[],
    )


async def create_event_logs_from_activity_record_id(
    club_id,
    event_type,
    source_title,
    activity_record_id,
    source_type,
    source_sub_type,
    logged_in_user,
    update_detail: Optional[UpdateDetail],
    description: str,
    impacted_users_detail: List[Optional[UserDetails]],
):
    """
    Create event logs based on the provided activity record ID, event type, and user.

    Args:
        club_id (str): club identifier
        event_type (str): The type of the event to be logged.
        source_title (str): title of the event log
        activity_record_id (str): activity id
        source_type (str): activity_type for ACTIVITY
        source_sub_type (str): source_sub_type
        logged_in_user: A tuple containing user information (user_id, user_details).
        update_detail (Optional[UpdateDetail]): updated details previous info and current info
        description (str): description of the update info
        impacted_users_detail (List[Optional[UserDetails]]): list of impacted user
    Returns:
        dict: A dictionary representing the created event log.
    """

    try:
        # Convert activity_record_id to string
        activity_record_id = str(activity_record_id)

        # Fetch user details from the database
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )

        # Create event log document based on retrieved information
        return await create_event_log_doc_from_activity_record_doc(
            club_id=club_id,
            event_type=event_type,
            source_title=source_title,
            source_id=activity_record_id,
            source_type=source_type,
            source_sub_type=source_sub_type,
            logged_in_user=logged_in_user,
            user_details=user_details,
            impacted_users_detail=impacted_users_detail,
            update_detail=update_detail,
            description=description,
        )

    except Exception as e:
        utils.raise_non_http_exception(e=e)


async def create_event_log_doc_from_activity_record_doc(
    club_id,
    event_type,
    source_title,
    source_id,
    source_type,
    source_sub_type,
    logged_in_user,
    user_details,
    impacted_users_detail: List[Optional[UserDetails]],
    update_detail: Optional[UpdateDetail],
    description: str,
):
    """
    Create an event log document from an activity record document and additional details.

    Args:
        club_id (str): club identifier
        event_type (str): The type of the event to be logged.
        source_title (str): title of the event log
        source_id (str): source identifier
        source_type (str): activity_type for ACTIVITY
        source_sub_type (str): source_sub_type
        logged_in_user: A tuple containing user information (user_id, user_details).
        user_details: details of the login user
        impacted_users_detail (List[Optional[UserDetails]]): list of impacted user
        update_detail (Optional[UpdateDetail]): updated details previous info and current info
        description (str): description of the update info
    Returns:
        dict: A dictionary representing the created event log.
    """

    # Create a dictionary containing the details for the event logs
    event_logs_doc = ClubEventLogsSchema(
        club_id=club_id,
        event_type=event_type,
        source_title=source_title,
        source_id=source_id,
        source_type=source_type,
        source_sub_type=source_sub_type,
        user_type=logged_in_user[1]["user_type"],
        user_mongo_id=user_details["user_mongo_id"],
        user_firebase_id=logged_in_user[0],
        user_email=user_details.get("user_email", ""),
        user_phone=user_details.get("user_phone", ""),
        user_name=user_details.get("user_name", ""),
        user_photo=user_details.get("user_photo", ""),
        impacted_users_detail=impacted_users_detail,
        update_detail=update_detail,
        description=description,
    ).dict(by_alias=True)

    # Store the event logs in the database
    return await database.create_event_logs_db(event_logs_doc)


async def create_multiple_event_logs_doc_from_source_ids(
    club_id,
    event_type,
    source_title,
    source_ids,
    source_type,
    source_sub_type,
    logged_in_user,
    user_details,
    impacted_users_detail: List[Optional[UserDetails]],
    update_details: List[Optional[UpdateDetail]],
    description: str,
):
    """
    Create an event log document from an activity record document and additional details.

    Args:
        club_id (str): club identifier
        event_type (str): The type of the event to be logged.
        source_title (str): title of the event log
        source_id (str): source identifier
        source_type (str): activity_type for ACTIVITY
        source_sub_type (str): source_sub_type
        logged_in_user: A tuple containing user information (user_id, user_details).
        user_details: details of the login user
        impacted_users_detail (List[Optional[UserDetails]]): list of impacted user
        update_detail (Optional[UpdateDetail]): updated details previous info and current info
        description (str): description of the update info
    Returns:
        dict: A dictionary representing the created event log.
    """

    event_logs_docs = []
    assert len(source_ids) == len(update_details), "Could not create event logs."
    for source_id, update_detail in zip(source_ids, update_details):
        # Create a dictionary containing the details for the event logs
        event_logs_doc = ClubEventLogsSchema(
            club_id=club_id,
            event_type=event_type,
            source_title=source_title,
            source_id=str(source_id),
            source_type=source_type,
            source_sub_type=source_sub_type,
            user_type=logged_in_user[1]["user_type"],
            user_mongo_id=user_details["user_mongo_id"],
            user_firebase_id=logged_in_user[0],
            user_email=user_details.get("user_email", ""),
            user_phone=user_details.get("user_phone", ""),
            user_name=user_details.get("user_name", ""),
            user_photo=user_details.get("user_photo", ""),
            impacted_users_detail=impacted_users_detail,
            update_detail=update_detail,
            description=description,
        ).dict(by_alias=True)
        event_logs_docs.append(event_logs_doc)

    # Store the event logs in the database
    return await database.create_multiple_event_logs_db(event_logs_docs)


async def create_event_logs_for_membership(
    club_id,
    membership_id,
    logged_in_user,
    event_type,
    before,
    after,
    membership_name,
    membership_type,
    impacted_firebase_ids,
    description,
):
    user_details = await database.get_user_info_for_event_db(
        user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
    )
    impacted_users_detail = []
    for item in impacted_firebase_ids:
        impacted_user_detail = await database.get_user_info_for_event_db(
            user_id=item, user_type=impacted_firebase_ids[item]
        )
        impacted_users_detail.append(impacted_user_detail)
    source_title = membership_name
    source_id = membership_id
    source_type = "Membership"
    source_sub_type = membership_type
    update_detail = {
        "before": before,
        "after": after,
    }

    event_logs_doc = ClubEventLogsSchema(
        club_id=club_id,
        event_type=event_type,
        source_title=source_title,
        source_id=str(source_id),
        source_type=source_type,
        source_sub_type=source_sub_type,
        user_type=logged_in_user[1]["user_type"],
        user_mongo_id=user_details["user_mongo_id"],
        user_firebase_id=logged_in_user[0],
        user_email=user_details.get("user_email", ""),
        user_phone=user_details.get("user_phone", ""),
        user_name=user_details.get("user_name", ""),
        user_photo=user_details.get("user_photo", ""),
        impacted_users_detail=impacted_users_detail,
        update_detail=update_detail,
        description=description,
    ).dict(by_alias=True)
    return await database.create_event_logs_db(event_logs_doc)
