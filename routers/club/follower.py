from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, status
from fastapi.responses import HTMLResponse

import database
import internal
import schemas
import utils
from CONSTANTS import DEFAULT_LIMIT
from internal import (
    get_all_club_subscribe_follower_ids,
    get_valid_follower_ids,
    send_email_to_the_followers,
    staff_check_for_my_club,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/get_followers_excluding_members",
    response_model=schemas.GetFollowers,
    status_code=status.HTTP_200_OK,
)
async def get_followers_excluding_members(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    limit: int = Query(
        default=0,
        example=DEFAULT_LIMIT,
        ge=0,
        # le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=DEFAULT_LIMIT,
        ge=0,
    ),
):
    club_ids = await internal.get_follower_hierachy_club_ids(club_id)

    return await internal.get_player_info_of_followers(
        club_ids=club_ids, include_members=False, limit=int(limit), skip=int(skip)
    )


@router.get(
    path="/crud", response_model=schemas.GetFollowers, status_code=status.HTTP_200_OK
)
async def get_followers_including_members(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    membership_id: Optional[str] = Query(
        default=None, example="666593192542103c4e43e32f"
    ),
    limit: int = Query(
        default=0,
        example=DEFAULT_LIMIT,
        ge=0,
        # le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=DEFAULT_LIMIT,
        ge=0,
    ),
):
    club_ids = await internal.get_follower_hierachy_club_ids(club_id)

    return await internal.get_player_info_of_followers(
        club_ids=club_ids,
        membership_id=membership_id,
        include_members=True,
        limit=int(limit),
        skip=int(skip),
    )


@router.post(
    path="/", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
)
async def create_a_follower(club_id: str, player_id: str):
    follower = await internal.create_follower_db(
        follower=schemas.CreateFollower(
            club_id=club_id, player_id=player_id, following=True
        )
    )

    if follower is None:
        utils.raise_exception(
            message=f"Follower not created for club_id: {club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Follower created successfully: {follower.inserted_id}",
        "user": {
            "_id": club_id,
        },
    }


@router.get(path="/unsubscribe", status_code=status.HTTP_200_OK)
async def unsubscribe_club_follower(
    player_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG12"),
    club_id: str = Query(example="sjLeihzwivTpZSYQ6QvbQdWYxG13"),
    token: str = Query(example="tjLeihzwivTpZSYQ6QvbQdWYxG14"),
):
    club_info = await internal.get_club_info_from_db(club_id)
    club_name = club_info.get("name")
    check_token = await utils.generate_token(player_id + club_id)
    if token != check_token:
        utils.raise_exception(message="Not a valid link")

    with open("templates/unsubscribe.html", "r") as file:
        html_content = file.read()
        html_content = html_content.replace("{{ club_name }}", club_name)

    return HTMLResponse(content=html_content)


@router.post(
    path="/unsubscribe",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def unsubscribe(request_body: schemas.UnsubscribeRequestBody):
    """
    Send Email to Selected Followers

    Args:
        request_body (schemas.UnsubscribeRequestBody): UnsubscribeRequestBody Schema
    Returns:
        JSONResponse: schemas.POSTResponse
    """
    player_id = request_body.player_id
    club_id = request_body.club_id
    token = request_body.token
    check_token = await utils.generate_token(player_id + club_id)
    if token != check_token:
        utils.raise_exception(message="Not a valid link")
    follower = await internal.unsubscribe_club_follower(
        club_id=club_id, player_id=player_id
    )

    if follower is None:
        utils.raise_exception(
            message=f"Follower not created for club_id: {club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Unsubscribe from club: {club_id} successfully",
        "user": {
            "_id": player_id,
        },
    }


@router.post(
    path="/send_mail",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def send_email_to_follower(
    request: Request,
    request_body: schemas.EmailClubFollowers,
    user=Depends(staff_check_for_my_club),
):
    """
    Send Email to Selected Followers

    Args:
        request (Request): Request data.
        request_body (schemas.EmailClubFollowers): EmailClubFollowers Schema
        user: Check Authenticate club user
    Returns:
        JSONResponse: schemas.POSTResponse
    """
    user_id = user[0]
    if user[1]["user_type"] == "STAFF":
        staff_info = await database.get_staff_full_info_from_db(user_id)
        club_id = staff_info.get("club_id", "")
    else:
        club_id = user[0]
    email_all_followers = request_body.email_all_followers
    follower_ids = request_body.follower_ids

    club_info = await database.get_club_full_info_from_db(club_id)
    if not club_info:
        utils.raise_exception(
            message=f"Club not found for club_id: {club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # get valid followers list
    follower_list = []
    if email_all_followers:
        follower_list = await get_all_club_subscribe_follower_ids(club_id)
    else:
        follower_list = await get_valid_follower_ids(club_id, follower_ids)

    club_name = club_info.get("name")
    if len(follower_list) > 0:
        send_email = await send_email_to_the_followers(
            club_name,
            club_id,
            follower_list,
            request_body.subject,
            request_body.body,
            str(request.base_url),
        )

        if send_email is None:
            utils.raise_exception(
                message=f"Error sending email for club_id: {club_id}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Email Sent Successfully",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.get(
    path="/get_unfollowed_followers",
    response_model=schemas.GetFollowers,
    status_code=status.HTTP_200_OK,
)
async def get_unfollowed_followers(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    limit: int = Query(
        default=0,
        example=DEFAULT_LIMIT,
        ge=0,
        # le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=DEFAULT_LIMIT,
        ge=0,
    ),
):
    return await internal.get_unfollowed_followers_db(
        club_id=club_id, limit=int(limit), skip=int(skip)
    )
