from fastapi import APIRouter, Depends, status
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse

from internal import get_current_user, verify_emaildb
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.post("/email/verify", include_in_schema=True)
async def verify_email(_id: str, current_user_uid: str = Depends(get_current_user)):
    if _id != current_user_uid[0]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have the permission!",
        )
    return JSONResponse(await verify_emaildb(_id))


# @router.post("/phone", include_in_schema=True)
# async def verify_phone(phone: str):
#     """Verify user phone with the code sent to their phone.

#     Args:
#         phone (str): Phone number of the user.

#     Raises:
#         ValueError: If the user is not found.

#     Returns:
#         bool: True if the phone number is verified successfully else False.

#     """
#     return True
