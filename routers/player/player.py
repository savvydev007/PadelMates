from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

import database
import internal
import schemas
from CONSTANTS import DEFAULT_LIMIT, DEFAULT_MAX_LIMIT
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/search",
    response_model=List[schemas.SearchedPlayer],
    status_code=status.HTTP_200_OK,
)
async def search_players(
    activity_record_id: Optional[str] = Query(
        default=None,
        description="Exclude players from this activity record.",
        example="657a5027e41108db8415f0f9",
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    follower: Optional[bool] = Query(default=None, example=True),
    either: bool = Query(example=True),
    member: Optional[bool] = Query(default=None, example=True),
    player_name: Optional[str] = Query(default=None, example="Nahid"),
    # player_email: Optional[str] = Query(example="john.doe@email.com"),
    limit: int = Query(
        default=0,
        example=DEFAULT_LIMIT,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=DEFAULT_LIMIT,
        ge=0,
    ),
    # user: str = Depends(internal.staff_check_for_booking),
):
    """Endpoint to search for a player.

    Args:
        club_id (str): Club identifier.
        user (str): Staff identifier obtained from the internal.staff_check_for_booking dependency.

    Returns:
        List[schemas.SearchedPlayer
    """

    return await internal.get_searched_players(
        activity_record_id=activity_record_id,
        club_id=club_id,
        follower=follower,
        either=either,
        member=member,
        player_name=player_name,
        limit=limit,
        skip=skip,
    )


@router.get(
    path="/credits",
    response_model=schemas.PlayerCredit,
    status_code=status.HTTP_200_OK,
)
async def get_credits_of_a_player(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user: str = Depends(internal.player_check),
):
    parent_id = await internal.get_credit_hierachy_club_ids(club_id)

    player_credit_info = await database.get_available_credit_info_of_players(
        player_ids=[user[0]],
        club_id=club_id,
        parent_id=parent_id,
    )
    sum_credits = await internal.get_available_credits_of_players(
        player_credit_info.get(user[0], [])
    )

    return {
        "credit_info": player_credit_info.get(user[0], []),
        "credit": sum_credits,
    }


@router.post(
    path="/credits",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_200_OK,
)
async def add_credits_to_player_with_credit_package(
    request_body: schemas.AddCreditsPostRequest,
    user: str = Depends(internal.player_check),
):
    """
    Endpoint to add credits to a player's account.

    Args:
        request_body (dict): Request body containing transaction_id and credit_package_id.
        club_id (str): Club identifier.
        user (str): Player identifier obtained from the internal.player_check dependency.

    Returns:
        dict: A dictionary containing the updated credit value.
    """

    updated_credit_and_history = await internal.buy_credit_by_player(
        credit_package_id=request_body.credit_package_id,
        transaction_id=request_body.transaction_id,
        player_id=user[0],
    )

    # Return the updated credit value in the response
    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Credits added successfully",
        "detail": updated_credit_and_history,
    }
