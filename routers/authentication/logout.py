from fastapi import APIRouter, Depends, status
from fastapi.responses import UJSONResponse
from firebase_admin import auth

import internal
import schemas
import utils
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.post(
    path="/", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
)
async def logout_user(current_user_uid: str = Depends(internal.get_current_user)):
    """
    Logs out a user by invalidating their session cookie.

    Args:
        current_user_id: The id of the current logged in user (club/player)

    Returns:
        UJSONResponse: A JSON response (200) with a message for a success, or an HTTP Exception (400) for a failure.
    """
    try:
        auth.revoke_refresh_tokens(current_user_uid[0])
        return UJSONResponse(
            content={
                "status_code": status.HTTP_200_OK,
                "success": True,
                "message": "User logged out successfully",
                "user": {
                    "_id": current_user_uid,
                },
            },
            status_code=status.HTTP_200_OK,
        )
    except Exception as e:
        utils.raise_exception(e=e)


## Logout User with Cookies
# @router.post(
#     path="/", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
# )
# async def logout_user(current_user_uid: str = Depends(internal.get_current_user)):
#     """
#     Logs out a user by invalidating their session cookie.

#     Args:
#         current_user_id: The id of the current logged in user (club/player)

#     Returns:
#         UJSONResponse: A JSON response (200) with a message for a success, or an HTTP Exception (400) for a failure.
#     """
#     try:
#         auth.revoke_refresh_tokens(current_user_uid)
#         response = UJSONResponse(
#             content={
#                 "status_code": status.HTTP_200_OK,
#                 "success": True,
#                 "message": "User logged out successfully",
#                 "user": {
#                     "_id": current_user_uid,
#                 },
#             },
#             status_code=status.HTTP_200_OK,
#         )
#         response.set_cookie(key="session", value="", expires=0)
#         return response

#     except Exception as e:
#         utils.raise_exception(e=e)
