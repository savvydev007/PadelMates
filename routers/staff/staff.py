from fastapi import APIRouter, Depends, Query, status
from firebase_admin import auth
from pydantic import EmailStr

import internal
import schemas
import utils
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=schemas.GetAllStaff,
    status_code=status.HTTP_200_OK,
)
async def get_all_staff_infos(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
):
    """Get all info of all staff of a club.

    Args:
        club_id (str)

    Returns:
        schemas.GetAllStaff
    """
    return {"staffs": await internal.get_all_staff_infos_db(club_id)}


@router.get(
    path="/crud",
    response_model=schemas.GetStaff,
    status_code=status.HTTP_200_OK,
)
async def get_a_staffs_info(staff_id: str):
    """Get all info of a staff of a club.

    Args:
        staff_id (str)

    Returns:
        schemas.GetStaff
    """

    return await internal.get_a_staff_info_db(staff_id)


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def create_staff(
    request_body: schemas.CreateStaff,
    user=Depends(internal.staff_check_for_my_club),
):
    """Create a staff.

    Args:
        request_body (schemas.CreateStaff)

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(request_body.club_id, user)

    # Create a new account in Firebase Authentication
    staff_record = await internal.create_new_account_without_password(
        email=request_body.email
    )

    # Set the custom user claims for the staff
    auth.set_custom_user_claims(
        staff_record.uid,
        {
            "user_type": "STAFF",
            "user_permission": request_body.dict()["permissions"],
            "club_id": request_body.dict()["club_id"],
        },
    )

    # Insert the new staff into the database
    request_body_data = request_body.dict()
    request_body_data["created_by"] = user[0]
    created_staff = await internal.create_staff_db(
        request_body=request_body_data, staff_record=staff_record
    )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Added an employee/staff. ID: {created_staff.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "staff_id": f"{created_staff.inserted_id}",
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_staff(
    club_id: str,
    staff_id: str,
    request_body: schemas.UpdateStaff,
    user=Depends(internal.staff_check_for_my_club),
):
    """Update a staff permission.

    Args:
        club_id (str)
        staff_id (str)
        request_body (schemas.UpdateStaff)

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(club_id, user)

    updated_staff = await internal.update_staff_db(staff_id, request_body)

    if updated_staff.modified_count < 1:
        utils.raise_exception(
            status_code=status.HTTP_404_NOT_FOUND,
            message=f"Staff not found or has been deleted: {staff_id}",
        )

    if request_body.email:
        await internal.update_staff_email_in_fb(
            id=staff_id, email=EmailStr(request_body.email)
        )

    if request_body.permissions is not None:
        auth.set_custom_user_claims(
            staff_id,
            {
                "user_type": "STAFF",
                "user_permission": request_body.dict()["permissions"],
                "club_id": club_id,
            },
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": updated_staff.modified_count > 0,
        "message": f"Updated staff Information for ID: {staff_id}",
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
async def delete_staff(
    club_id: str,
    staff_id: str,
    user=Depends(internal.staff_check_for_my_club),
):
    """Remove a staff.

    Args:
        club_id (str)
        staff_id (str)

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(club_id, user)

    await internal.remove_staff_from_fb(staff_id)
    deleted_staff = await internal.remove_staff_db(staff_id)

    if deleted_staff.modified_count < 1:
        utils.raise_exception(
            status_code=status.HTTP_404_NOT_FOUND,
            message=f"Staff not found or already deleted: {staff_id}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": deleted_staff.modified_count > 0,
        "message": f"Staff deleted successfully: {staff_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }
