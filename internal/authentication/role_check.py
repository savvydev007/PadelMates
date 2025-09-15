from typing import List, Optional

from fastapi import Depends

import utils
from CONSTANTS import STAFF_PERMISSIONS
from log import logger

from .token import get_current_user


class RoleChecker:
    """
    Role Checker Class. Creates Role Checking Instances for various routes.
    """

    def __init__(
        self,
        allowed_roles: List,
        only_allow_access_to: Optional[STAFF_PERMISSIONS] = None,
    ):
        """Instantiates the Role Checker Class

        Args:
            allowed_roles (List): List of allowed roles
            only_allow_access_to (List[STAFF_PERMISSIONS], optional): List of allowed permissions for staff. Defaults to None.

        """
        self.allowed_roles = allowed_roles
        self.only_allow_access_to = only_allow_access_to

    def __call__(self, user=Depends(get_current_user)):
        uid = user[0]
        custom_claims = user[1]

        logger.info(
            f"Path: {utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno} \nReceived custom claims: {user}"
        )
        # checks if user has a role, if doesn't, then sets it to PLAYER
        if custom_claims is None:
            if "PLAYER" not in self.allowed_roles:
                utils.raise_exception(
                    message="Player CANNOT access this Route!",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )
            else:
                custom_claims = {"user_type": "PLAYER"}
                return uid, custom_claims

        # checks if user has the required role
        if custom_claims["user_type"] not in self.allowed_roles:
            utils.raise_exception(
                message=f"User with role {custom_claims['user_type']} CANNOT access this route!"
            )

        # if user is STAFF, then checks if staff has the required permission
        if (
            custom_claims["user_type"] == "STAFF"
            and self.only_allow_access_to is not None
        ):
            permitted_sections = [
                section
                for section in custom_claims["user_permission"]
                if custom_claims["user_permission"][section] is True
            ]

            # print(f"PERMITTED SECTIONS: {permitted_sections}")

            if self.only_allow_access_to not in permitted_sections:
                utils.raise_exception(
                    message=f"User with role {custom_claims['user_type']} CANNOT ACCESS {self.only_allow_access_to}. User CAN only ACCESS {permitted_sections}"
                )

        return uid, custom_claims


## Create Instances for Role Checking
player_check = RoleChecker(allowed_roles=["PLAYER"])
staff_check_for_booking = RoleChecker(
    allowed_roles=["CLUB", "STAFF"], only_allow_access_to="booking"
)
staff_check_for_my_club = RoleChecker(
    allowed_roles=["CLUB", "STAFF"], only_allow_access_to="my_club"
)
allow_all_users_for_booking = RoleChecker(
    allowed_roles=["CLUB", "STAFF", "PLAYER"], only_allow_access_to="booking"
)
# staff_check_for_statistics = RoleChecker(allowed_roles=["CLUB", "STAFF"], only_allow_access_to="statistics")
# staff_check_for_ai_analytics = RoleChecker(allowed_roles=["CLUB", "STAFF"], only_allow_access_to="ai_analytics")
# staff_check_for_community = RoleChecker(allowed_roles=["CLUB", "STAFF"], only_allow_access_to="community")
# staff_check_for_chat = RoleChecker(allowed_roles=["CLUB", "STAFF"], only_allow_access_to="chat")
