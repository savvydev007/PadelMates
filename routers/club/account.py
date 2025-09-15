from fastapi import APIRouter, status
from pydantic import EmailStr

import internal
import schemas
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(path="/email", response_model=EmailStr, status_code=status.HTTP_200_OK)
async def get_club_admin_email(club_id: str):
    """Verifies JWT. Returns the email address of the admin.

    Returns:
        email: Email address of admin as string
    """

    return await internal.get_club_admin_emailFB(club_id=club_id)


@router.patch(
    path="/email", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
)
async def update_club_admin_email(club_id: str, new_email: EmailStr):
    """Verifies JWT. Changes the email address of the admin.

    Returns:
        JSONResponse: A JSON response for successfully changing email, or an HTTP Exception (400) for a failure.
    """

    await internal.update_club_admin_emailFB(club_id=club_id, new_email=new_email)

    return {
        "status_code": 200,
        "success": True,
        "message": f"Email changed to {new_email}",
        "user": {"_id": club_id},
    }
