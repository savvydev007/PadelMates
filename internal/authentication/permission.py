from typing import Dict

import internal
import utils


async def get_permission_of_user_from_db(
    user_id: str, user_type: str, custom_claims: Dict[str, str]
):
    """Get permission of a user from database.

    Args:
        user_id (str): Unique id of the user in mongodb
        user_type (USER_TYPE): Type of the user. Can be one of the USER_TYPE ["players", "clubs", "staffs"]

    Returns:
        Dict: Permission of the user in the form of a dict


    """

    if user_type == "clubs":
        club = await internal.get_club_info_from_db(id=user_id)
        try:
            return (
                club.get("permissions")
                if club.get("permissions") is not None
                else {
                    "mobile_booking": False,
                    "booking": True,
                    "statistics": True,
                    "ai_analytics": True,
                    "my_club": True,
                    "community": True,
                    "chat": True,
                }
            )
        except Exception as e:
            utils.raise_exception(e=e)

    elif user_type == "players":
        utils.raise_exception(
            message="Permission of players is not available. Only applicable for clubs and staffs",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    elif user_type == "staffs":
        club_info = await internal.get_club_info_from_db(id=custom_claims["club_id"])
        club_permissions = club_info.get("permissions")
        staff = await internal.get_a_staff_info_db(staff_id=user_id)

        if staff.get("permissions") is not None:
            try:
                staff_permission = staff.get("permissions")

                if club_permissions and club_permissions.get("booking") is False:
                    staff_permission["booking"] = club_permissions.get("booking")

                return staff_permission
            except Exception as e:
                utils.raise_exception(e=e)
        else:
            utils.raise_exception(
                message="Old Staff! Doesn't have any permissions field",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
