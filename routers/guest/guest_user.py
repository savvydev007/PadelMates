from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

import database
import internal
import schemas
import utils
from CONSTANTS import DEFAULT_LIMIT, DEFAULT_MAX_LIMIT
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/search",
    response_model=List[schemas.GuestUserSearch],
    status_code=status.HTTP_200_OK,
)
async def search_guest_players(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    guest_player_name: Optional[str] = Query(default=None, example="Nahid"),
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
):
    """Endpoint to search for a guest usert.

    Args:
        club_id (str): Club identifier.
        guest_player_name: Optional[str]

    Returns:
        List[schemas.GuestUserSearch]
    """

    club_infos = await internal.get_club_info_from_db(club_id)
    parent_club_info = club_infos.get("parent_club_info")
    is_parent = (
        parent_club_info.get("has_child_club", False) if parent_club_info else False
    )

    # Initialize club_ids to query
    club_ids = [club_id]

    # If it's a parent club, then it can see all the guest players of its children
    if is_parent:
        # Query to get all children club IDs of the given club_id
        club_ids.extend(await database.get_child_club_ids(club_id))

    # Guest players of the club_id itself
    return await database.search_guests_by_name_db(
        club_ids=club_ids,
        guest_player_name=guest_player_name,
        limit=limit,
        skip=skip,
    )


@router.get(
    path="/crud",
    response_model=List[schemas.GuestUserInfo],
    status_code=status.HTTP_200_OK,
)
async def get_club_guest_users(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    guest_user_id: Optional[str] = Query(
        default=None, example="65a6367a9c3d9cb6186f23d6"
    ),
    user=Depends(internal.staff_check_for_my_club),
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
):
    """
    Retrieve a list of guest users for a specific club.

    Parameters:
    - club_id (str): The ID of the club for which to retrieve guest users.
    - guest_user_id (str): The ID of the guest_user_id
    - user: The user making the request, checked for staff permissions for the club.
    - limit (int): The maximum number of guest users to retrieve (default: 0, min: 0, max: 100).
    - skip (int): Skip the specified number of results to get the next set of results.

    Returns:
    - List[schemas.GuestUserInfo]: A list of guest user information.

    Example:
        get_club_guest_users(
            club_id="rjLeihzwivTpZSYQ6QvbQdWYxG13",
            guest_user_id = "65bb7d2ea2e1fc8b80a328a5"
            limit=20,
            skip=0
        )
    """

    if guest_user_id:
        await internal.check_guest_user_permission(guest_user_id, user[0])

    club_infos = await internal.get_club_info_from_db(club_id)
    parent_club_info = club_infos.get("parent_club_info")
    is_parent = (
        parent_club_info.get("has_child_club", False) if parent_club_info else False
    )

    # Initialize club_ids to query
    club_ids = [club_id]

    # If it's a parent club, then it can see all the guest players of its children
    if is_parent:
        # Query to get all children club IDs of the given club_id
        club_ids.extend(await database.get_child_club_ids(club_id))

    return await database.get_club_guest_users_db(
        club_ids=club_ids,
        guest_user_id=guest_user_id,
        limit=limit,
        skip=skip,
    )


@router.patch(
    path="/crud",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_200_OK,
)
async def update_guest_user_info(
    request_body: schemas.UpdateGuestUserInfo,
    guest_user_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_my_club),
):
    """Router: Update guest user info.

    Args:
        request_body: schemas.UpdateGuestUserInfo
        guest_user_id: str
        user: Depends on(internal.staff_check_for_my_club)
    """

    user_club_id = user[0]
    await internal.check_guest_user_permission(guest_user_id, user_club_id)

    update_guest_user = await internal.update_guest_user_internal(
        guest_user_id=guest_user_id,
        update_dict=request_body,
    )

    if not update_guest_user:
        utils.raise_exception(
            message="Failed to update guest user info",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": update_guest_user,
        "message": "Guest User Updated successfully.",
        "detail": {"guest_user_id": guest_user_id},
    }


@router.delete(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def remove_guest_user(
    guest_user_id: str = Query(example="64358d25fceae1de27eba551"),
    user=Depends(internal.staff_check_for_my_club),
):
    """
    Router: Delete Guest User.

    Args:
        guest_user_id: str
        user: Depends on(internal.staff_check_for_my_club)
    Returns:
        schemas.POSTResponse
    """

    user_club_id = user[0]
    await internal.check_guest_user_permission(guest_user_id, user_club_id)

    deleted_guest_user = await internal.remove_guest_user_internal(
        guest_user_id=guest_user_id,
    )

    if not deleted_guest_user:
        utils.raise_exception(
            message="Failed to delete guest user info",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Guest user deleted successfully.",
        "user": {
            "guest_user_id": guest_user_id,
        },
    }


@router.post(
    path="/crud",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_guest_user(
    request_body: schemas.CreateGuestUserInfo,
    user=Depends(internal.staff_check_for_my_club),
):
    """
    Create a new guest user.

    Parameters:
    - request_body (schemas.CreateGuestUserInfo): The data for creating the guest user.
    - user (Depends): The user information obtained from internal.staff_check_for_my_club.

    Returns:
    - dict: A dictionary containing the status code, success flag, message, and user information of the created guest user.

    Raises:
    - Exception: If failed to update guest user info.
    """
    user_type = user[1]["user_type"]

    if user[0] != request_body.club_id:
        utils.raise_exception(
            message="Not allowed to create guest for other clubs",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    guest_user = await database.create_guest_user_database(guest_user_data=request_body)

    if not guest_user:
        utils.raise_exception(
            message="Failed to create guest user",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Guest User Created successfully.",
        "detail": {
            "_id": user[0],
            "user_type": user_type,
            "guest_user_id": str(guest_user.inserted_id),
        },
    }
