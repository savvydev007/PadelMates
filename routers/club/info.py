from fastapi import APIRouter, Depends, Query, status
from pydantic import EmailStr

import database
import schemas
import utils
from CONSTANTS import SUPPORT_ACCOUNT_FB_ID, CollInfo, DBInfo
from database.mongo_connect import mongodb_client
from internal import (
    get_club_info_detail_response,
    get_club_level_system_db,
    remove_club,
    restore_club,
    staff_check_for_my_club,
    update_club_email_in_fb,
    update_club_info_in_db,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/", response_model=schemas.GETClubResponse, status_code=status.HTTP_200_OK
)
async def get_club_info(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
):
    return await get_club_info_detail_response(club_id)


@router.patch("/")
async def update_club_info(
    request_body: schemas.UpdateClubInfo,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(staff_check_for_my_club),
):
    await utils.user_auth(club_id, user)

    # TODO: Send email verification
    if request_body.email:
        await update_club_email_in_fb(id=club_id, email=EmailStr(request_body.email))

    return await update_club_info_in_db(club_id, request_body)


@router.delete(
    path="/remove", response_model=schemas.CUDResponse, status_code=status.HTTP_200_OK
)
async def delete_club(
    club_id: str = Query(example="GfKXH3Rh5JOu3C27lP6Ew9LzPQq1"),
    user=Depends(staff_check_for_my_club),
):
    """
    Endpoint to delete a club by marking it as removed in the database.
    - only padelmates support account can delete clubs.
    - it will update the db to set removed=True
    - update the firebase user record custom claims to None
    - all staffs of the club will be deleted from firebase and removed=true in db

    Parameters:
        club_id (str): The unique identifier of the club to be deleted.
        user: The user making the request, validated by 'staff_check_for_my_club'.

    Returns:
        dict: A response indicating the success of the deletion.
    """

    # Only the Padelmates support account can delete clubs.
    if user[0] != SUPPORT_ACCOUNT_FB_ID:
        utils.raise_exception(
            status_code=status.HTTP_403_FORBIDDEN,
            message="You don't have the permission to delete the club!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Remove the club by marking removed as False in the database.
    await remove_club(club_id)

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Club with ID: {club_id} successfully deleted",
        "detail": {},
    }


@router.patch(
    path="/restore", response_model=schemas.CUDResponse, status_code=status.HTTP_200_OK
)
async def restore_deleted_club(
    club_id: str = Query(example="GfKXH3Rh5JOu3C27lP6Ew9LzPQq1"),
    user=Depends(staff_check_for_my_club),
):
    """
    Endpoint to restore a club by removed=False in the database.
    - only padelmates support account can restore clubs.
    - it will update the db to set removed=False
    - update the firebase user record custom claims to set user_type=CLUB
    - deleted staff users will not be restored

    Parameters:
        club_id (str): The unique identifier of the club to be restored.
        user: The user making the request, validated by 'staff_check_for_my_club'.

    Returns:
        dict: A response indicating the success of the restoration.
    """

    # Only the Padelmates support account can restore clubs.
    if user[0] != SUPPORT_ACCOUNT_FB_ID:
        utils.raise_exception(
            status_code=status.HTTP_403_FORBIDDEN,
            message="You don't have the permission to restore the club!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Restore the club by marking removed as False in the database.
    await restore_club(club_id)

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Club with ID: {club_id} successfully restored",
        "detail": {},
    }


@router.get(path="/level_system/", status_code=status.HTTP_200_OK)
async def get_club_level_system(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
):

    result = await get_club_level_system_db(club_id)

    return result
