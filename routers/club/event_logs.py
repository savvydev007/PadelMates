from typing import List, Optional

from bson import Decimal128, ObjectId
from fastapi import APIRouter, Depends, Query, status
from pydantic.json import ENCODERS_BY_TYPE

import utils
from CONSTANTS import (
    DEFAULT_LIMIT,
    DEFAULT_MAX_LIMIT,
    EVENT_LOG_SEARCH_KEYS,
    EVENT_LOG_SUP_TYPE,
)
from database import (
    get_all_event_logs_for_club_id_db,
    get_event_logs_by_types_db,
    get_event_logs_from_query_db,
)
from internal import get_current_user
from log import LoggingRoute
from schemas import ClubEventLogsSchemaResponse, GETEventLogResponse

ENCODERS_BY_TYPE[Decimal128] = str
ENCODERS_BY_TYPE[ObjectId] = str

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=List[ClubEventLogsSchemaResponse],
    status_code=status.HTTP_200_OK,
)
async def get_all_event_logs(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    limit: int = Query(
        default=0,
        example=DEFAULT_LIMIT,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=DEFAULT_LIMIT,
        ge=0,
    ),
    user=Depends(get_current_user),
):
    """
    Retrieve all event logs for a given club ID.

    Parameters:
    - club_id (str): The ID of the club for which event logs are to be retrieved.
    - user (UserType, optional): The current authenticated user. Defaults to None.

    Returns:
    - List[ClubEventLogsSchemaResponse]: A list of event logs for the specified club ID.
    """

    # Check user authorization before proceeding
    await utils.user_auth(club_id=club_id, user=user)

    # Call the function to get all event logs for the club ID
    event_logs = get_all_event_logs_for_club_id_db(
        club_id=club_id, limit=limit, skip=skip
    )
    for event_log in event_logs:
        if event_log.get("__v", 0) >= 2:
            event_log["activity_record_id"] = event_log.get("source_id")
            event_log["activity_type"] = event_log.get("source_type")

    return event_logs


@router.get(
    path="/by_type",
    response_model=List[ClubEventLogsSchemaResponse],
    status_code=status.HTTP_200_OK,
)
async def get_all_even_logs_by_type(
    event_type: EVENT_LOG_SUP_TYPE = Query(
        example="ACTIVITY",
        description="The type of event logs to be retrieved.",
    ),
    event_type_id: str = Query(
        example="64a72ce8108f6dfce87e1e73",
        description="The ID of the event type for which event logs are to be retrieved. Will be valid ObjectId str",
    ),
    club_id: str = Query(example="gekABhDLi9YwbIG1Z28CVe3o9GA2"),
    limit: int = Query(
        default=0,
        example=DEFAULT_LIMIT,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=DEFAULT_LIMIT,
        ge=0,
    ),
    user=Depends(get_current_user),
):
    """
    Retrieve all event logs for a given club ID.

    Parameters:
    - event_type (EVENT_LOG_SUP_TYPE): The type of event logs to be retrieved.
    - event_type_id (str): The ID of the event type for which event logs are to be retrieved.
    - club_id (str): The ID of the club for which event logs are to be retrieved.
    - user (UserType, optional): The current authenticated user. Defaults to None.

    Returns:
    - List[ClubEventLogsSchemaResponse]: A list of event logs for the specified club ID.
    """

    # Check user authorization before proceeding
    await utils.user_auth(club_id=club_id, user=user)

    # Call the function to get all event logs for the club ID
    event_logs = get_event_logs_by_types_db(
        club_id=club_id,
        event_type_id=event_type_id,
        event_type=event_type,
        limit=limit,
        skip=skip,
    )

    for event_log in event_logs:
        if event_log.get("__v", 0) >= 2:
            event_log["activity_record_id"] = event_log.get("source_id")
            event_log["activity_type"] = event_log.get("source_type")

    return event_logs


@router.get(
    path="/search",
    response_model=List[GETEventLogResponse],
    status_code=status.HTTP_200_OK,
)
async def get_event_logs(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    search_key: Optional[EVENT_LOG_SEARCH_KEYS] = Query(
        default=None, example="user_name"
    ),
    search_value: Optional[str] = Query(default=None, example="Nahid"),
    limit: int = Query(
        default=0,
        example=DEFAULT_LIMIT,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=0,
        ge=0,
    ),
    user=Depends(get_current_user),
):
    """
    Retrieve event logs for a specific club based on search parameters.

    Args:
        club_id (str): The ID of the club for which event logs are retrieved.
        search_value (str): The value to search for within various fields.
        limit (int): The maximum number of documents to retrieve (default is 0, meaning no limit).
        skip (int): The number of documents to skip before starting to return documents (default is 0).
        user (dict): User information obtained from the authentication token.

    Returns:
        List[ClubEventLogsSchema]: List of event logs matching the specified query parameters.

    Raises:
        HTTPException: If the user is not authorized to access the club.

    Example:
        event_logs = await get_event_logs(
            club_id='rjLeihzwivTpZSYQ6QvbQdWYxG13',
            search_value='65a76c5ba7585214d7bd59ee',
            limit=10,
            skip=0,
        )
    """

    # Check user authorization before proceeding
    await utils.user_auth(club_id=club_id, user=user)

    if (search_key and not search_value) or (search_value and not search_key):
        utils.raise_exception(
            message="Search value is required when search key is provided and vice versa",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Call the function to get all event logs for the club ID
    event_logs = await get_event_logs_from_query_db(
        club_id=club_id,
        search_key=search_key,
        search_value=search_value,
        limit=limit,
        skip=skip,
    )

    for event_log in event_logs:
        if event_log.get("__v", 0) < 2:
            event_log["source_id"] = event_log.get("activity_record_id")
            event_log["source_type"] = event_log.get("activity_type")

    return event_logs
