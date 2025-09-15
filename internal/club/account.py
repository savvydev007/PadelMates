from firebase_admin import auth
from pydantic import EmailStr

import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client, pyrebase_app


async def get_club_admin_emailFB(club_id: str):
    """Verifies JWT. Returns the email address of the admin.

    Returns:
        email: Email address of admin as string
    """

    try:
        email = mongodb_client[DBInfo.database][CollInfo.clubs].find_one(
            {"_id": club_id}, {"email": 1, "_id": 0}
        )
        return email["email"] if email is not None else None

    except Exception as e:
        utils.raise_exception(e=e)


async def update_club_admin_emailFB(club_id: str, new_email: EmailStr):
    """Verifies JWT. Changes the email address of the admin.

    Returns:
        JSONResponse: A JSON response for successfully changing email, or an HTTP Exception (400) for a failure.
    """

    try:
        auth.update_user(uid=club_id, email=new_email)

        mongodb_client[DBInfo.database][CollInfo.clubs].update_one(
            {"_id": club_id},
            {"$set": {"email": new_email}},
        )
        return new_email

    except Exception as e:
        utils.raise_exception(e=e)


async def update_club_admin_passwordFB(email: EmailStr):
    """Reset password for club admin.
    Verifies JWT and sends a link to that email to reset the password.

    Args:
        pyrebase: Pyrebase class, initialized in main.py and passed through

    Returns:
        JSONResponse: A JSON response for a successfull email sent, or an HTTP Exception (400) for a failure.
    """

    try:
        pyrebase_app.auth().send_password_reset_email(email)

    except Exception as e:
        utils.raise_exception(e=e)
