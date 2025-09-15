from typing import List

from fastapi import APIRouter, Depends, Query, status

import schemas
import utils
from database import get_all_court_info_db, get_future_activity_records_with_court_id_db
from internal import (
    add_court_in_db,
    get_a_court_from_db,
    get_current_user,
    remove_court_from_db,
    staff_check_for_my_club,
    update_court_in_db,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/", response_model=List[schemas.GetCourt], status_code=status.HTTP_200_OK
)
async def get_all_courts(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(get_current_user),
):
    return await get_all_court_info_db(club_id, None)


@router.get(
    path="/crud", response_model=schemas.GetSingleCourt, status_code=status.HTTP_200_OK
)
async def get_a_court(
    court_id: str = Query(example="6436697488e254903dc834df"),
    user=Depends(get_current_user),
):
    court = await get_a_court_from_db(court_id)

    if court is None:
        utils.raise_exception(
            message=f"Court Not Found with id: {court_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return court


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_court(request_body: schemas.Court, user=Depends(staff_check_for_my_club)):
    await utils.user_auth(request_body.club_id, user)

    court = await add_court_in_db(request_body, user)
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Court created successfully. ID: {court.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "court_id": str(court.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_court(
    court_id: str,
    request_body: schemas.UpdateCourt,
    user=Depends(staff_check_for_my_club),
):
    court = await update_court_in_db(court_id, request_body, user)
    if court is None:
        utils.raise_exception(
            message=f"Court Not Found with id: {court_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Court updated successfully for court_id: {court['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.delete(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_court(court_id: str, user=Depends(staff_check_for_my_club)):
    """
    Delete a court from the database.

    Args:
        court_id (str): The ID of the court to be deleted.
        user: The user details obtained from the authentication system.

    Returns:
        dict: A dictionary containing the status, success flag, message, and user details.
    """

    # Get activity records associated with the court from the database.
    future_activity_records = await get_future_activity_records_with_court_id_db(
        court_id
    )

    # Check if there are any activity records for the court.
    if future_activity_records:
        utils.raise_exception(
            message="Court can't be deleted as it has future activities.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Remove the court and its future activity records from the database.
    court = await remove_court_from_db(court_id, user)

    # # Check if the court was not found in the database.
    if not court:
        utils.raise_exception(
            message=f"Court Not Found with id: {court_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Court deleted successfully for court_id: {court['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }
