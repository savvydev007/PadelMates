from typing import Optional

from fastapi import APIRouter, Response, status

import schemas
from database import pyrebase_app

# from internal import check_invite_id  # initialize_session_cookie,
from internal import sign_in_user
from log import logger

# Initialize API Router
router = APIRouter()


# @router.post(path="/player/{invite_id}")
@router.post(
    path="/", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
)
async def login_with_email(
    request_body: schemas.LoginCred, response: Response, invite_id: Optional[str] = None
):

    current_user_token, refresh_token, uid = await sign_in_user(
        email=request_body.email,
        password=request_body.password,
        pyrebase=pyrebase_app,
    )

    ## Check if signin was from invitation link and update invitation status
    # if isinstance(invite_id, str) and len(invite_id) == 24 and invite_id.isalnum():
    #     invite = await check_invite_id(invite_id=invite_id, email=request_body.email)

    #     if invite:
    #         print(f"\n\n Invitation: {invite} \n\n")
    #         await update_invite_status(invite_id=invite_id, status="accepted")

    logger.info(f"\n Current User Token: {current_user_token} \n")
    logger.info(f"\n Refresh Token: {refresh_token} \n")

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Successfully signed in.",
        "user": {"_id": uid, "jwt": current_user_token, "refresh_token": refresh_token},
    }


## Sign in and initialize session cookie
# @router.post(path="/player/{invite_id}")
# @router.post(
#     path="/", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
# )
# async def login_with_email(
#     request_body: schemas.LoginCred, response: Response, invite_id: Optional[str] = None
# ):

#     current_user_token, _, uid = await sign_in_user(
#         email=request_body.email,
#         password=request_body.password,
#         pyrebase=pyrebase_app,
#     )

#     ## Check if signin was from invitation link and update invitation status
#     if isinstance(invite_id, str) and len(invite_id) == 24 and invite_id.isalnum():
#         invite = await check_invite_id(invite_id=invite_id, email=request_body.email)

#         if invite:
#             print(f"\n\n Invitatiion: {invite} \n\n")
#             await update_invite_status(invite_id=invite_id, status="accepted")

#     print(f"\n Current User Token: {current_user_token} \n")
#     await initialize_session_cookie(token_id=current_user_token, response=response)

#     return {
#         "status_code": status.HTTP_200_OK,
#         "success": True,
#         "message": "Successfully signed in.",
#         "user": {"_id": uid},
#     }


## sign in using firebase rest api endpoints with aiohttp in internal/login.py
# @router.post(path="/")
# @router.post(path="/{invite_id}")
# async def signin(request_body: schemas.LoginAuth, response: Response, invite_id: Optional[str] = None):
#     try:
#         current_user = await sign_in_user(request_body)

#         ## Check if signin was from invitation link and update invitation status
#         if (
#             not isinstance(current_user, Exception)
#             and isinstance(invite_id, str)
#             and len(invite_id) == 24
#             and invite_id.isalnum()
#         ):
#             invite = await check_invite_id(invite_id=invite_id, email=request_body.email)
#             if invite:
#                 print(invite)
#                 await update_invite_status(invite_id=invite_id, status="accepted")

#         ## Create Session Cookie
#         # print(f"\n\n Current user: {current_user} \n\n")
#         token_id = current_user['idToken']
#         expires_in = datetime.timedelta(days=14) # cookie duration: minimum: 5mins, maximum: 14days

#         session_cookie = await initialize_session_cookie(token_id, expires_in)

#         expires = datetime.datetime.now() + expires_in
#         print(f"\n\n Expires at: {expires.astimezone()} \n\n")

#         response.set_cookie(
#             key="session",
#             value=session_cookie,
#             expires=expires,
#             httponly=True,
#             secure=True,
#             )

#         return {'message': 'Login Successfull!'}

#     except Exception as e:
#         return e
