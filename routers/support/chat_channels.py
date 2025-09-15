from fastapi import APIRouter, Depends, Query, status

import database
import utils
from internal import create_chat_channel_from_record_db, staff_check_for_booking
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.post(path="/create/{record_id}", status_code=status.HTTP_200_OK)
async def support_create_chat_channels_with_chat_channels_members(
    record_id: str,
    user=Depends(staff_check_for_booking),
):
    """
    Endpoint to create a chat channel for a given activity record ID.

    Parameters:
    - record_id (str): The unique identifier of the activity record. (Query parameter)
    - user: Dependency on staff_check_for_booking for user authentication.

    Returns:
    dict: A dictionary containing information about the created chat channel.
    """

    # Retrieve information about the activity record
    activity_record = await database.get_activity_record_info_db(
        activity_record_id=record_id
    )
    # Check if the activity record exists
    if activity_record is None:
        utils.raise_exception(
            message="Activity record not found for the provided ID.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    allowed_activities = ["Match", "Training", "Tournament"]

    if activity_record.get("activity_type") not in allowed_activities:
        utils.raise_exception(
            message="Chat Channel cannot be created for this type of activity.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Check if a chat channel already exists for the record
    chat_channel = await database.get_chat_channels_info_db(id=record_id)
    if chat_channel is not None:
        utils.raise_exception(
            message="ChatChannel is already created for this record.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Create a chat channel from the activity record
    await create_chat_channel_from_record_db(activity_record=activity_record)

    return {
        "_id": record_id,
        "activityId": activity_record.get("activity_id"),
        "message": "ChatChannels is successfully created.",
    }


@router.get(path="/create", status_code=status.HTTP_200_OK)
async def support_create_missing_chat_channels_from_records(
    start_datetime: int = Query(example="1690848000000"),
    end_datetime: int = Query(example="1704067199000"),
    user=Depends(staff_check_for_booking),
):
    """
    Create missing chat channels for recurrent activity records after a specific date.

    Parameters:
    - start_datetime: int, the start date and time (in some format) for filtering activity records.
    - end_datetime: int, the end date and time (in some format) for filtering activity records.
    - user: User, an instance of the User class obtained through staff_check_for_booking dependency.

    Returns:
    - dict: A dictionary containing a message and a list of created chat channels' IDs.
    """

    # Define the allowed activities for which channels will be created
    allowed_activities = ["Training", "Tournament"]

    # Fetch activity records after the specified start date
    activity_records = (
        await database.get_all_recurrent_activity_records_after_specific_date(
            allowed_activities=allowed_activities,
            start_datetime=start_datetime,
            end_datetime=end_datetime,
        )
    )

    # List to store IDs of created chat channels
    created_channels = []

    activity_records_ids = [
        activity_record.get("_id") for activity_record in activity_records
    ]
    chat_channels_docs = await database.get_chat_channels_info_from_ids_db(
        activity_records_ids
    )
    chat_channels_docs_map = {
        str(chat_channel_doc["_id"]): chat_channel_doc
        for chat_channel_doc in chat_channels_docs
    }

    # Iterate over each activity record
    for activity_record in activity_records:
        # Check if a chat channel already exists for the activity record
        chat_channel = chat_channels_docs_map.get(str(activity_record.get("_id")))
        if chat_channel is None:
            # If no chat channel exists, create one
            await create_chat_channel_from_record_db(activity_record=activity_record)
            created_channels.append(activity_record.get("_id"))

    # Return a response containing a message and the list of created chat channels' IDs
    return {
        "message": f"ChatChannels are successfully created for {len(created_channels)} records.",
        "created_channels_id": created_channels,
    }
