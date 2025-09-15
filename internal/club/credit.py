from typing import Dict, List

import internal
from schemas.activity_join import CreditInfo


async def check_parent_club_and_allow_credits(club_id: str) -> bool:
    """Helper function to check if a club is a parent club and whether credits are allowed.

    Args:
        club_id: str

    Returns:
        bool: Whether the club is allowed to create or manage credits.
    """
    club_info = await internal.get_club_info_from_db(club_id)
    parent_club_info = club_info.get("parent_club_info")
    is_parent = (
        parent_club_info.get("has_child_club", True) if parent_club_info else True
    )

    parent_club_id = club_info.get("parentClubId")
    is_parent = (True if not parent_club_id or (isinstance(parent_club_id, str) and parent_club_id.strip() == "") else is_parent)

    if not is_parent:
        parent_infos = await internal.get_club_info_from_db(parent_club_id)
        parent_club_info = parent_infos.get("parent_club_info")
        allow_credits = (
            parent_club_info.get("allow_child_credits", False)
            if parent_club_info
            else False
        )

        if not allow_credits:
            return False
        return True

    return True


async def get_available_credits_of_players(credit_info_list: List[Dict]):
    """Helper function to sum of credit info list.

    Args:
        credit_info_list: List[CreditInfo]

    Returns:
        float: sum of credits.
    """
    return float(
        sum(
            credit["credits"]
            for credit in credit_info_list
            if credit["credits"] is not None
        )
    )
