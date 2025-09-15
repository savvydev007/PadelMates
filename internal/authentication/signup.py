from firebase_admin import auth
from firebase_admin.auth import UserRecord
from pydantic import EmailStr, SecretStr
from pymongo.results import InsertOneResult

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import insert_new_user_db, mongodb_client


async def create_new_account(email: EmailStr, password: SecretStr) -> UserRecord:
    """Creates a new club or user account with the given email and password using Firebase Authentication

    Args:
        email (EmailStr): Email address.
        password (SecretStr): password

    Raises:
        HTTPException: 400 if any error occurs

    Returns:
        UserRecord: Firebase UserRecord object
    """

    try:
        return auth.create_user(email=email, password=password.get_secret_value())

    except Exception as e:
        utils.raise_exception(e=e)


async def create_new_account_without_password(email: EmailStr) -> UserRecord:
    """Creates a new staff account with the given email using Firebase Authentication

    Args:
        email (EmailStr): Email address.

    Raises:
        HTTPException: 400 if any error occurs

    Returns:
        UserRecord: Firebase UserRecord object
    """

    try:
        return auth.create_user(email=email)

    except Exception as e:
        utils.raise_exception(e=e)


async def insert_new_club(
    request_body: schemas.ClubSignup, club_record: UserRecord
) -> InsertOneResult:
    # sourcery skip: move-assign-in-block, use-fstring-for-concatenation
    """Inserts a new club into the database

    Args:
        request_body (schemas.ClubSignup): Club data provided by the user
        club_record (UserRecord): Club data provided by Firebase

    Raises:
        HTTPException: 400 if any error occurs

    Returns:
        InsertOneResult: MongoDB InsertOneResult object
    """

    try:
        # Store the club data in the database
        club_dict = request_body.dict(exclude={"password"})
        club_dict.update(
            {
                "_id": club_record.uid,
                "email_verified": club_record.email_verified,
                "phone_number_verified": False,
                "photo_url": club_record.photo_url,
                "disabled": club_record.disabled,
                "registered_at": club_record.user_metadata.creation_timestamp,
                "last_login_at": club_record.user_metadata.last_sign_in_timestamp,
            }
        )

        inserted_club = mongodb_client[DBInfo.database][CollInfo.clubs].insert_one(
            club_dict
        )
    except Exception as e:
        utils.raise_exception(e=e)

    return inserted_club


async def insert_new_player(
    request_body: schemas.PlayerUserSignup, player_record: UserRecord
) -> InsertOneResult:
    # sourcery skip: move-assign-in-block, use-fstring-for-concatenation
    """Inserts a new player into the database

    Args:
        request_body (schemas.PlayerSignup): Player data provided by the user
        player_record (UserRecord): Player data provided by Firebase

    Raises:
        HTTPException: 400 if any error occurs

    Returns:
        InsertOneResult: MongoDB InsertOneResult object
    """

    try:
        request_body.firebaseUID = player_record.uid
        player = request_body.dict(exclude={"password"})

    except Exception as e:
        utils.raise_exception(e=e)

    return await insert_new_user_db(player)
