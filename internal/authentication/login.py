import pyrebase as pb
from fastapi import status
from pydantic import EmailStr, SecretStr

import utils


async def sign_in_user(
    email: EmailStr, password: SecretStr, pyrebase: pb.pyrebase.Firebase
):
    """
    Logs in a user and gets a JWT token from Google Firebase's authentication.

    Args:
        email: User's Email address as a string
        password: User's password as a string. Password restrictions
        pyrebase: Pyrebase class, initialized in main.py and passed through

    Returns:
        JWT: JWT token from Google Firebase's authentication
        uid: User's unique ID from Google Firebase's authentication
    """

    try:
        user = pyrebase.auth().sign_in_with_email_and_password(
            email=str(email), password=password.get_secret_value()
        )

        return user["idToken"], user["refreshToken"], user["localId"]

    except Exception as e:
        utils.raise_exception(status_code=status.HTTP_401_UNAUTHORIZED, e=e)


# async def initialize_session_cookie(token_id: str, response: Response):
#     """
#     Creates a session cookie with tokenID and sets and expiration time for the created cookie

#     Args:
#         token_id: jwt token after logging in
#         response: Response object from fastapi
#     """

#     try:
#         # cookie duration: minimum: 5mins, maximum: 14days
#         expires_in = datetime.timedelta(days=14)

#         ## Create Session Cookie
#         session_cookie = auth.create_session_cookie(
#             id_token=token_id, expires_in=expires_in
#         )

#         expires = datetime.datetime.now(datetime.timezone.utc) + expires_in
#         print(f"\n\nExpires at Local: {expires.astimezone()}")
#         print(f"Expires at UTC: {expires} \n\n")

#         response.set_cookie(
#             key=SESSION_KEY,
#             value=session_cookie,
#             expires=int(expires.timestamp() * 1e3),
#             httponly=False,
#             secure=True,
#             samesite=None,
#         )

#     except Exception as e:
#         utils.raise_exception(e=e)
