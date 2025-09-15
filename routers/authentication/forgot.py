from fastapi import APIRouter, status
from pydantic import EmailStr

import internal
import schemas
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.patch(
    path="/password",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_club_admin_password(email: EmailStr):
    """If any user forgot their password and they know their email,
        they can use this function to reset their password or
        if they want to change their password.

    Args:
        email (EmailStr): The email of the user.

    Raises:
        HTTPException: If the email is not found in the database.

    Returns:
        schemas.POSTResponse: POSTResponse with status_code, success, message and user info.
    """

    await internal.update_club_admin_passwordFB(email=email)

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Email sent to reset password at {email}",
        "user": {"_id": ""},
    }


# async def forgot_password_with_phone_number(phone_number: str) -> str:
#     """If any user forgot their password and they know their phone number,
#         they can use this function to reset their password.

#     Args:
#         phone_number (str): The phone number of the user.

#     Raises:
#         HTTPException: If the phone number is not found in the database.

#     Returns:
#         str: A message saying that the reset link has been sent.
#     """

#     return f"Reset link sent to {phone_number}"
