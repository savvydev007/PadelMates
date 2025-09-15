import starlette.status as status
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse

import internal
import schemas
import utils
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=schemas.GetPlayerMemberships,
    status_code=status.HTTP_200_OK,
)
async def get_all_memberships(
    club_id: str,
    current_user_uid: str = Depends(internal.get_current_user),
):
    """Get all memberships of the club."""

    return {
        "memberships": await internal.get_all_membershipsdb(
            club_id=club_id, player_id=current_user_uid[0]
        )
    }


@router.get(
    path="/crud",
    response_model=schemas.GetAllPlayerMemberships,
    status_code=status.HTTP_200_OK,
)
async def get_all_memberships_of_a_player(
    current_user_uid: str = Depends(internal.get_current_user),
):
    """Get all memberships of a player."""

    return {
        "memberships": await internal.get_all_memberships_of_a_player_from_db(
            player_id=current_user_uid[0]
        )
    }


@router.post(
    path="/crud", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
)
async def add_player_to_a_membership_by_player(
    request_body: schemas.AddPlayerToMembership,
    user=Depends(internal.player_check),
):
    """Create a member by adding a player to a membership."""

    if request_body.player_id != user[0]:
        utils.raise_exception(
            message="You CANNOT add others to a membership. Only YOURSELF!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    member = await internal.subscripte_to_membership(request_body=request_body)

    # Updating the club_player_memberships doc
    membership_infos = await internal.get_all_club_membershipdb(
        [request_body.membership_id]
    )
    if membership_infos[0]:
        infos = membership_infos[0]
        start_date = infos.get("start_date", 0)
        end_date = infos.get("end_date", 0)

    membership_details = schemas.MembershipDetail(
        membership_id=request_body.membership_id,
        start_date=start_date,
        end_date=end_date,
    )

    await internal.add_club_player_membership(
        request_body.club_id, request_body.player_id, membership_details
    )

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


@router.get("/redirected/")
async def redirected(invite_id: str, player_exists: bool):
    """Temporary redirect function. Should be removed later upon receiving mobile enf link

    Args:
        invite_id: str

    Returns:
        str
    """

    if invite_id == "None":
        return "Invite Expired!"

    if player_exists:
        return (
            f"invite_id = {invite_id} --- player_exists = {player_exists}"
            f" --- Will be redirected to mobile app to login"
        )

    else:
        return (
            f"invite_id = {invite_id} --- player_exists = {player_exists}"
            f" --- Will be redirected to mobile app to register"
        )


@router.get("/be_a_member/", response_class=RedirectResponse)
async def be_a_member(club_id: str):
    """Redirects to another link.

    Args:
        invite_id: str

    Returns:
        RedirectResponse
    """

    # email = await internal.get_invite_info(invite_id=invite_id)
    # if email is not None:
    #     player_exists = await database.check_player_user_email_exists(email=email)
    # else:
    #     player_exists = False

    redirect_to_url = f"padelmates://club/{club_id}"

    return RedirectResponse(
        url=redirect_to_url,
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
    )


@router.patch(
    path="/crud", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
)
async def cancel_membership_by_player(
    club_id: str,
    membership_id: str,
    request: Request,
    user=Depends(internal.player_check),
):
    """Cancel membership by player"""

    cancelled_membership = await internal.cancel_membership_by_player_in_db(
        request=request,
        club_id=club_id,
        membership_id=membership_id,
        player_id=user[0],
    )

    if cancelled_membership is None:
        utils.raise_exception(
            message=f"Failed to CANCEL membership of player: {user[0]} with club: {club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Membership cancelled successfully",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "followers_id": str(cancelled_membership.upserted_id),
        },
    }
