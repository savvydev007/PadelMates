from typing import Dict

from fastapi import APIRouter, Depends, Request, status

import internal
import schemas
import utils
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=schemas.GetMemberships,
    status_code=status.HTTP_200_OK,
)
async def get_some_info_of_all_memberships(club_id: str):
    """Get all memberships of the club."""

    club_ids = await internal.get_membership_hierachy_club_ids(club_id)

    # Fetch memberships for the current club
    return {
        "memberships": await internal.get_some_info_of_all_membershipsdb(
            club_ids=club_ids
        ),
    }


@router.get(
    path="/crud",
    response_model=schemas.GetMembershipInfo,
    status_code=status.HTTP_200_OK,
)
async def get_a_membership(membership_id: str):
    """Get the Club Membership for the given membership_id.

    Args:

        membership_id (str) : ID of membership.

    Returns:

        membership schema.GetMembershipInfo : Membership info
    """

    membership = await internal.get_club_membershipdb(membership_id=membership_id)

    if membership is None:
        utils.raise_exception(
            message=f"Membership not found for membership_id: {membership_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return membership


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_a_private_or_public_membership(
    club_id: str,
    request: Request,
    request_body: schemas.CreateMembership,
    user=Depends(internal.staff_check_for_my_club),
):
    """Create a new membership for the club.

    Args:

        type (str): "Public" | "Private"
        name (str): Name of the membership
        start_date (int): Start date of the membership millisecond timestamp
        end_date (int): End date of the membership millisecond timestamp
        discount (int): Discount percentage max 100
        discount_validity (dict): Validity of discount for booking, matches, tournaments, or training
        information (str): Information about the membership

    Public Membership Args:

        price (int): Price of the membership
        period (str): Period of the membership: "Monthly" | "Yearly"
        usp_1 (str): Unique selling point 1
        usp_2 (str): Unique selling point 2
        usp_3 (str): Unique selling point 3
        usp_4 (str): Unique selling point 4
        hidden (bool): False

    Private Membership Args:

        sub_type: "BASIC" | "One-Time Pass"
        price (float): Price of the membership
        member_list (list): List of player ids
        invite_list (list): List of emails to be invited
    """
    allow_memberships = await internal.is_membership_allowed(str(club_id))
    if not allow_memberships:
        utils.raise_exception(
            message="Child club could not create memberships info",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Create membership
    request_body.created_by = user[0]
    created_membership = await internal.add_new_club_membership(
        club_id=club_id, request_body=request_body, request=request, logged_in_user=user  # type: ignore
    )

    if created_membership is None:
        utils.raise_exception(
            message=f"Error creating membership for club_id: {club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"{request_body.type} Membership created successfully: {created_membership.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "membership_id": str(created_membership.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_a_membership(
    club_id: str,
    membership_id: str,
    edit_membership: schemas.UpdateMembership,
    user=Depends(internal.staff_check_for_my_club),
):
    """Update Membership for the given membership_id

    Args:
        membership_id (str) : ID of membership.
        edit_membership (schemas.CreateMembership) : Information for edit_membership.
    """

    await utils.user_auth(club_id, user)

    allow_memberships = await internal.is_membership_allowed(str(club_id))
    if not allow_memberships:
        utils.raise_exception(
            message="Child club could not update memberships info",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    updated_membership = await internal.update_club_membershipdb(
        membership_id=membership_id,
        edit_membership=edit_membership,
        logged_in_user=user,
    )
    if updated_membership is None:
        utils.raise_exception(
            message=f"Membership not found for membership_id: {membership_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Membership updated successfully for membership_id: {membership_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.delete(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def remove_a_membership(  # TODO: Remove all the members from the membership
    club_id: str,
    membership_id: str,
    request: Request,
    user=Depends(internal.staff_check_for_my_club),
):
    """Delete Club Membership for the given membership_id.

    Args:
        club_id (str) : ID of club.
        membership_id (str) : ID of membership.
    """

    allow_memberships = await internal.is_membership_allowed(str(club_id))
    if not allow_memberships:
        utils.raise_exception(
            message="Child club could not delete memberships info",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    await utils.user_auth(club_id, user)
    jwt_token = str(request.headers.get("Authorization"))
    deleted_memberships, deleted_members = await internal.remove_club_membershipdb(
        membership_id=membership_id, jwt_token=jwt_token, logged_in_user=user
    )

    if deleted_memberships is None:
        utils.raise_exception(
            message=f"Membership not found, it might be already deleted for membership_id: {membership_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": (
            "1 Membership deleted successfully"
            f" and {deleted_members} members removed: {membership_id}"
        ),
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.get(
    path="/member",
    response_model=schemas.GetMembershipMembers,  # TODO: Change to schema
    status_code=status.HTTP_200_OK,
)
async def get_all_members(membership_id: str):
    """Get some information of All Club Members for the given membership_id.

    Args:
        membership_id (str) : ID of membership.

    Returns:
        JSONResponse: schemas.POSTResponse
    """

    return {
        "members": await internal.get_all_membersdb(membership_id=membership_id),
    }


@router.post(
    path="/invite",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def invite_player_to_membership(
    request_body: schemas.InviteIn,
    request: Request,
    user=Depends(internal.staff_check_for_my_club),
):
    """Invite a player to a membership.

    Args:
        request_body (schemas.InviteIn): InviteIn
        player_email (EmailStr): Player Email Address
    """

    # if request_body.club_id != user[0]:
    #     raise HTTPException(
    #         status_code=status.HTTP_403_FORBIDDEN,
    #         detail="You don't have the permission!",
    #     )

    invite_created, send_invite = await internal.send_invite(
        invite_info=request_body, request=request
    )

    if invite_created is None:
        utils.raise_exception(
            message=f"Error creating invite for club_id: {request_body.club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    if send_invite is None:
        utils.raise_exception(
            message=f"Error sending invite for club_id: {request_body.club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Invite sent successfully to {request_body.player_email}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


# ------------------- #
#        Staff        #
# ------------------- #
@router.get(
    path="/staffs",
    response_model=schemas.GetStaffNames,
    status_code=status.HTTP_200_OK,
)
async def get_authorized_staffs_list(club_id: str):
    """Get all staffs of the club with access permission.

    Args:
        club_id (str)

    Returns:
        schemas.GetStaffNames
    """

    return {
        "staffs": await internal.get_authorized_staffs_db(
            club_id=club_id, permission="my_club"
        )
    }


@router.post(
    path="/membership_discount",
    response_model=Dict[str, float],
    status_code=status.HTTP_200_OK,
)
async def get_player_membership_discount(
    request_body: schemas.PlayerMembershipDiscount,
):
    """Get discount given book time.

    Args:
        player_id: str
        club_id: str
        activity_type: schemas.ACTIVITY
        start_datetime: int
        end_datetime: int

    Returns:
        float
    """

    return await internal.get_player_membership_discount_db(request_body)
