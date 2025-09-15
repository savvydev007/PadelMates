from firebase_admin import auth
from firebase_admin.auth import UserRecord
from pydantic import EmailStr

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def create_staff_db(request_body: dict, staff_record: UserRecord):
    """Create a staff.

    Args:
        request_body (schemas.CreateStaff)

    Returns:
        created document
    """
    try:
        # Store the staff data in the database
        staff_dict = request_body  # exclude={"password"})
        staff_dict.update(
            {
                "_id": staff_record.uid,
                "email_verified": staff_record.email_verified,
                "phone_number_verified": False,
                "photo_url": staff_record.photo_url,
                "disabled": staff_record.disabled,
                "registered_at": staff_record.user_metadata.creation_timestamp,
                "last_login_at": staff_record.user_metadata.last_sign_in_timestamp,
            }
        )
        staff = schemas.Staff(**staff_dict)

        return mongodb_client[DBInfo.database][CollInfo.staffs].insert_one(
            staff.dict(by_alias=True)
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_a_staff_info_db(staff_id: str):
    """Get all info of a staff of a club.

    Args:
        staff_id (str)

    Returns:
        schemas.GetStaff
    """
    try:
        staff = mongodb_client[DBInfo.database][CollInfo.staffs].find_one(
            {"_id": staff_id}
        )

        assert staff is not None, "Staff not found"
        return staff

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_staff_infos_db(club_id: str):
    """Get all info of all staff of a club.

    Args:
        club_id (str)

    Returns:
        schemas.GetAllStaff
    """
    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.staffs].find(
                {"club_id": club_id, "removed": {"$ne": True}}
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_staff_email_in_fb(id: str, email: EmailStr) -> UserRecord:
    """
    Updates email of the staff in Firebase(fb) and returns the UserRecord object with updated email

    Args:
        id (str): Unique _id of the user in MongoDb that matches with the Firbase uid
        email (EmailStr): New email address of the user

    Returns:
        UserRecord: Updated Firebase UserRecord object
    """

    try:
        user: UserRecord = auth.update_user(uid=id, email=email)
        return user.email

    except Exception as e:
        utils.raise_exception(e=e)


async def update_staff_db(staff_id: str, request_body: schemas.UpdateStaff):
    """Update a staff permission.

    Args:
        staff_id (str)
        request_body (schemas.UpdateStaff)
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.staffs].update_one(
            {"_id": staff_id, "removed": {"$ne": True}},
            {"$set": request_body.dict(exclude_none=True)},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_staff_from_fb(id: str):
    """Remove a staff from Firebase.

    Args:
        id (str): Unique _id of the user in MongoDb that matches with the Firbase uid

    Returns:
        None
    """
    try:
        auth.delete_user(uid=id)

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_staff_db(staff_id: str):
    """Remove a staff.

    Args:
        club_id (str)
        staff_id (str)

    Returns:
        removed item
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.staffs].update_one(
            {"_id": staff_id, "removed": {"$ne": True}}, {"$set": {"removed": True}}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_authorized_staffs_db(club_id: str, permission: str):
    """Get the id and names of all staffs with permission.

    Args:
        club_id (str)
        permission (str)

    Returns:
        schemas.GetStaffNames
    """

    try:
        staffs = list(
            mongodb_client[DBInfo.database][CollInfo.staffs].find(
                {
                    "club_id": club_id,
                    f"permissions.{permission}": True,
                    "removed": {"$ne": True},
                },
                {"_id": 1, "name": 1},
            )
        )

        # for item in staffs:
        #     item["_id"] = str(item["_id"])

        return staffs

    except Exception as e:
        utils.raise_exception(e=e)
