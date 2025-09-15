from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

import internal
import schemas
from CONSTANTS import ACTIVITY_INTERVAL, ACTIVITY_TYPE, DEFAULT_LIMIT, DEFAULT_MAX_LIMIT
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=List[schemas.AllActivityPlayerResponse],
    status_code=status.HTTP_200_OK,
)
async def get_all_activities_of_club(
    club_id: str,
    activity_type: Optional[ACTIVITY_TYPE] = None,
    limit: int = 0,
    skip: int = 0,
    current_user_uid: str = Depends(internal.get_current_user),
):
    return await internal.get_all_activities_of_a_club_from_db(
        club_id=club_id,
        activity_type=activity_type,
        limit=limit,
        skip=skip,
    )


@router.get(
    path="/history",
    response_model=List[schemas.GetUserActivityHistory],
    status_code=status.HTTP_200_OK,
)
async def get_all_activities_of_player(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    interval: ACTIVITY_INTERVAL = Query(example="PAST"),
    player_id: Optional[str] = Query(
        default=None,
        description="Either player_id or guest_name is required",
        example="NT9vp7ONfxcZTUAmxDOZ7EymCFX2",
    ),
    guest_name: Optional[str] = Query(
        default=None,
        description="Both player_id and guest_name cannot be provided together",
        example="Edward",
    ),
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
):
    return await internal.get_user_activity_history(
        club_id=club_id,
        interval=interval,
        player_id=player_id,
        guest_name=guest_name,
        limit=limit,
        skip=skip,
    )


# @router.get(
#     path="/",
#     # response_model=add response model after finalizing the fields of matches, tournaments, training
#     status_code=status.HTTP_200_OK,
# )
# async def get_all_activities_of_player(
#     player_id: str,
#     activity_type: Optional[ACTIVITY_TYPES] = None,
#     limit: int = 0,
#     skip: int = 0,
#     current_user_uid: str = Depends(internal.get_current_user),
# ):

#     # if player_id != current_user_uid:
#     #     utils.raise_exception(message="You CANNOT view others' activities !!!",
#     path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
# )

#     return {
#         "current_activites": await internal.get_all_activities_of_a_player_from_db(
#             player_id=player_id,
#             activity_type=activity_type,
#             limit=limit,
#             skip=skip,
#         )
#     }
