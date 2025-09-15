import database
import internal
import schemas
import utils


async def update_guest_user_internal(
    guest_user_id: str, update_dict: schemas.UpdateGuestUserInfo
):
    """Update Guest User"""

    guest_user_info = await database.get_guest_user_by_id(guest_user_id=guest_user_id)

    try:
        assert (
            guest_user_info
        ), f"Guest User info not found for guest_user_id: {guest_user_id}"
        assert update_dict, "update_dict is empty"

        await database.update_guest_user_db(
            guest_user_id=guest_user_id, guest_user_dict=update_dict
        )

        return True

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_guest_user_internal(guest_user_id: str):
    """
    Remove Guest User
    Args:
        guest_user_id: str

    Returns:

    """
    guest_user_info = await database.get_guest_user_by_id(guest_user_id=guest_user_id)

    try:
        assert (
            guest_user_info
        ), f"Guest User info not found for guest_user_id: {guest_user_id}"

        await database.remove_guest_user(guest_user_id=guest_user_id)

        return True

    except Exception as e:
        utils.raise_exception(e=e)


async def check_guest_user_permission(guest_user_id: str, user_club_id: str):
    """Helper function to check if the user has permission to update/delete the guest user.

    Args:
        guest_user_id: str
        user_club_id: str

    Returns:
        Tuple[dict, bool]: guest_infos and is_parent_of
    """
    guest_infos = await database.get_guest_user_by_id(guest_user_id)
    guest_club_id = guest_infos.get("club_id")

    is_guest_of = user_club_id == guest_club_id
    is_parent_of = await internal.is_parent_of(user_club_id, guest_club_id)

    if not (is_guest_of or is_parent_of):
        utils.raise_exception(
            message="You don't have permission to access - update/delete this guest user",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
