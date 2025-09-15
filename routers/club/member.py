from fastapi import APIRouter, Depends, Query, Request, status

import internal
import schemas
import utils
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=schemas.GetFollowersAndMembers,
    status_code=status.HTTP_200_OK,
)
async def get_all_followers_and_members(club_id: str):
    """Get some information of All Club Members of the logged in club.

    Args:
        club_id (str) : ID of club.

    Returns:
        schemas.GetFollowersAndMembers
    """
    club_ids = await internal.get_follower_hierachy_club_ids(club_id)

    return {
        "followers_and_members": await internal.get_all_followers_and_members_db(
            club_ids=club_ids
        )
    }


@router.get(
    path="/crud",
    response_model=schemas.GetFollowersAndMembersInfo,
    status_code=status.HTTP_200_OK,
)
async def get_a_member_info(club_id: str, player_id: str):
    """Get the member info from given club_id and player_id.

    Args:
        club_id (str) : ID of a club.
        player_id (str) : ID of a player.

    Returns:
        schemas.GetFollowersAndMembersInfo
    """

    member = await internal.get_a_member_infodb(club_id=club_id, player_id=player_id)
    if member is None:
        utils.raise_exception(
            message=f"Member info not found for club_id: {club_id}, player_id: {player_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return member


@router.post(
    path="/crud", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
)
async def add_player_to_a_membership(
    club_id: str,
    request_body: schemas.CreateMember,
    user=Depends(internal.staff_check_for_my_club),
):
    """Create a member by adding a player to a membership with a given player_id and membership_id.

    Args:
        club_id (str) : ID of club
        request_body: schemas.CreateMember

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(club_id, user)

    member = await internal.add_player_to_membershipdb(
        new_member=schemas.InsertFollowerAndMember(
            **request_body.dict(), club_id=club_id
        ),
        logged_in_user=user,
    )
    if member is None:
        utils.raise_exception(
            message=(
                f"Member not created for player_id: {request_body.player_id} "
                f"and membership_id: {request_body.membership_id}"
            ),
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Adding the membership to the club_player_memberships doc
    # membership_details = schemas.MembershipDetail(
    #     membership_id=request_body.membership_id,
    #     start_date=request_body.start_datetime,
    #     end_date=request_body.end_datetime,
    # )

    # await internal.add_club_player_membership(
    #     club_id, request_body.player_id, membership_details
    # )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Member created successfully: {member.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "member_id": str(member.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_member_info(
    request_body: schemas.UpdateMember,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    member_id: str = Query(example="64ddb97b14b23957fd59b73e"),
    user=Depends(internal.staff_check_for_my_club),
):
    """Update the member information.

    Args:
        club_id (str) : ID of club.
        member_id (str) : ID of member.
        new_membership : new membership.
        credit (int) : Optional. To add and deduct credit from member.

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(club_id, user)

    response = await internal.update_members_membership_infodb(
        member_id=member_id,
        member_info=request_body,
        club_id=club_id,
        update=True,
        logged_in_user=user,
    )

    if response is None:
        utils.raise_exception(
            message=f"Member not updated for member_id: {member_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Updating the club_player_memberships doc
    member_firebaseUID = await internal.get_player_id_from_member_id(member_id)
    if member_firebaseUID:
        updated_membership_details = schemas.MembershipDetail(
            membership_id=request_body.membership_id,
            start_date=request_body.start_datetime,
            end_date=request_body.end_datetime,
        )
        await internal.update_club_player_membership(
            club_id, member_firebaseUID, updated_membership_details
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Updated successfully: {member_id}",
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
async def remove_member_from_a_membership(
    club_id: str,
    member_id: str,
    membership_id: str,
    request: Request,
    user=Depends(internal.staff_check_for_my_club),
):
    """Remove a member from a membership.

    Args:
        club_id (str) : ID of club.
        member_id (str) : ID of member.

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(club_id, user)

    # Delete from club_player_memberships document
    member_firebaseUID = await internal.get_player_id_from_member_id(member_id)
    if member_firebaseUID:
        await internal.delete_club_player_membership(
            club_id, member_firebaseUID, membership_id
        )

    jwt_token = str(request.headers.get("Authorization"))

    resp = await internal.remove_member_from_a_membershipdb(
        member_id=member_id,
        membership_id=membership_id,
        jwt_token=jwt_token,
        logged_in_user=user,
    )
    if resp is None:
        utils.raise_exception(
            message=f"Member not removed for member_id: {member_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Member deleted successfully: {member_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }
