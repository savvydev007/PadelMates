from typing import Union

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth

import utils
from log import logger


async def get_current_user(
    credential: Union[HTTPAuthorizationCredentials, None] = Depends(
        HTTPBearer(auto_error=False)
    ),
):
    """
    Checks if a user is logged in by authenticating the JWT token with Google Firebase Auth.

    Args:
        credential: HTTP Credentials for security

    Returns:
        decoded_token: The JWT token in decoded form, containing various user information.
    """

    if credential is None:
        utils.raise_exception(
            status_code=status.HTTP_401_UNAUTHORIZED,
            message="Bearer authentication required. Please pass bearer token in the authorization header.",
            headers={"WWW-Authenticate": 'Bearer realm="auth_required"'},
        )
    else:
        try:
            decoded_token = auth.verify_id_token(credential.credentials)
            # print(f"\n\n Decoded Token: {decoded_token} \n\n")

            ## Testing custom_claims
            uid = decoded_token["uid"]
            user = auth.get_user(uid)
            custom_claims = user.custom_claims
            logger.info(f"\n\n Custom Claims: {custom_claims} \n\n")

        except Exception as e:
            logger.error("JWT Exception Occurred")
            logger.error(e)
            utils.raise_exception(
                status_code=status.HTTP_401_UNAUTHORIZED,
                message="Invalid authentication credentials. Please provide a valid JWT token.",
                e=e,
                headers={"WWW-Authenticate": 'Bearer error="invalid_token"'},
            )

    return uid, custom_claims


# async def get_user_token(
#     rqst: Request,
#     res: Response,
#     credential: HTTPAuthorizationCredentials = Depends(HTTPBearer(auto_error=False)),
# ):
#     """
#     Checks if a user is logged in by authenticating the JWT token with Google Firebase Auth.

#     Args:
#         rqst: A request calling this argument. For testing via code rather than on browser.
#         res: A JSON response from the Login Function containing a JWT Token.
#         credential: HTTP Credentials for security

#     Returns:
#         decoded_token: The JWT token in decoded form, containing various user information.
#     """
#     try:
#         decoded_token = auth.verify_id_token(credential.credentials)
#     except Exception:

#         try:
#             print("Trying with request body.")
#             headers = rqst.headers
#             jwt = headers.get("Authorization")
#             print(f"jwt:{jwt}")
#             decoded_token = auth.verify_id_token(jwt)

#         except Exception as e:
#             utils.raise_exception(e=e)

#     res.headers["WWW-Authenticate"] = 'Bearer realm="auth_required"'
#     return decoded_token


## For Session Cookie
# class CookieVerifier(APIKeyCookie):
#     """
#     Validates the cookie, inherits the APIKeyCookie to add a customizable behavior to __call__

#     """

#     async def __call__(self, request: Request):
#         session_cookie = request.cookies.get(self.model.name)
#         # print(f"\n\n Session Cookie {session_cookie} \n\n")
#         try:
#             decoded_token: dict = auth.verify_session_cookie(
#                 session_cookie, check_revoked=True
#             )
#         except (auth.InvalidSessionCookieError, ValueError) as e:
#             raise HTTPException(
#                 status_code=401,
#                 detail="Your session has expired, please login again",
#             ) from e
#         # print(f"\n\n Decoded Token: {decoded_token}\n\n")
#         return decoded_token


# async def get_current_user(
#     decoded_token: dict = Depends(CookieVerifier(name="session")),
# ):
#     """
#     Returns the user_id for the current user

#     Args:
#         decoded_token: the decoded_token details after verifying cookie

#     Returns:
#         the user_id (str) of the currently logged in user
#     """
#     return decoded_token["user_id"]
