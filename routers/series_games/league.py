from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

import database
import internal
import schemas
import utils
from internal.authentication.role_check import (
    allow_all_users_for_booking,
    staff_check_for_my_club,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.post(
    path="/",
    status_code=status.HTTP_201_CREATED,
)
async def create_series_game(
    request_body: schemas.CreateLeague,
    user=Depends(staff_check_for_my_club),
    booking: bool = Query(True),
):
    """
    Create League

    Args:
        request_body (schemas.CreateLeague): CreateLeague Schema
        user: Check Authenticate club user
        booking (bool): Flag to decide if save with booking court or not
    """
    club_id = await utils.get_club_id_from_club_staff_user(user)

    return await internal.create_series_db(
        create_league=request_body, user_id=club_id, user=user, booking=booking
    )


@router.post(
    path="/draft",
    status_code=status.HTTP_201_CREATED,
)
async def create_series_game_draft(
    request_body: schemas.league.CreateDraftLeague,
    user=Depends(staff_check_for_my_club),
):
    """
    Create Draft League

    Args:
        request_body (schemas.league.CreateDraftLeague): CreateDraftLeague Schema
        user: Check Authenticate club user
    """
    club_id = await utils.get_club_id_from_club_staff_user(user)
    request_body.clubId = club_id
    try:
        league_id = await internal.create_draft_series_db(
            create_draft_league=request_body, user_id=club_id
        )
        return {"_id": league_id}
    except Exception as e:
        utils.raise_exception(
            message=f"League draft can not be created: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


@router.get(
    path="/{league_id}",
    response_model=schemas.GetLeague,
    status_code=status.HTTP_200_OK,
)
async def get_league_info(league_id: str, user=Depends(allow_all_users_for_booking)):
    return await internal.get_series_league_full_info_from_db(league_id)


@router.delete(
    path="/{league_id}",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_league_info(league_id: str, user=Depends(allow_all_users_for_booking)):
    try:
        await internal.soft_delete_league_and_related_entities(league_id)
        return {
            "message": "League and related entities soft deleted successfully",
            "success": True,
            "status_code": status.HTTP_200_OK,
            "user": {
                "_id": user[0],
                "user_type": user[1]["user_type"],
            },
        }
    except Exception as e:
        utils.raise_exception(
            message=f"League can not be Updated: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


@router.get(
    path="/",
    response_model=List[Optional[schemas.GetLeagueList]],
    status_code=status.HTTP_200_OK,
)
async def get_league_list_info(user=Depends(allow_all_users_for_booking)):
    club_id = await utils.get_club_id_from_club_staff_user(user)
    return await internal.get_series_league_list_info_from_db(club_id)


@router.patch(
    path="/{league_id}",
    status_code=status.HTTP_200_OK,
)
async def update_league_info(
    league_id: str,
    request_body: schemas.UpdateLeague,
    user=Depends(staff_check_for_my_club),
):
    """
    Create League

    Args:
        league_id (str): Object id of the league
        request_body (schemas.CreateLeague): Update schema of update league
        user: Check Authenticate club user
    """
    club_id = await utils.get_club_id_from_club_staff_user(user)
    try:
        league_id = await internal.update_series_db(
            league_id=league_id, update_league=request_body, club_id=club_id, user=user
        )
        return {"_id": league_id}
    except Exception as e:
        utils.raise_exception(
            message=f"League can not be Updated: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


@router.get(
    path="/{league_id}/teams",
    response_model=List[Optional[schemas.GetTeamList]],
    status_code=status.HTTP_200_OK,
)
async def get_league_teams_info(
    league_id: str,
    preferredDivisionLevel: int = 0,
    user=Depends(allow_all_users_for_booking),
):
    league_data = await internal.get_league_full_info_from_db(league_id)
    if league_data is None:
        utils.raise_exception(
            message=f"League not exist for the league id {league_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return await internal.get_team_list_from_db(league_id, preferredDivisionLevel)


@router.post(
    path="/{league_id}/season",
    status_code=status.HTTP_201_CREATED,
)
async def create_league_season(
    league_id, request_body: schemas.NewSeason, user=Depends(staff_check_for_my_club)
):
    """
    Create Season

    Args:
        league_id: unique id of the league
        request_body (schemas.CreateSeason): CreateSeason Schema
        user: Check Authenticate club user
    """
    club_id = await utils.get_club_id_from_club_staff_user(user)
    request_body.leagueId = league_id
    series_data = await internal.get_league_full_info_from_db(league_id)
    league_type = series_data.get("leagueType", "NORMAL")
    booking_required = True if league_type == "NORMAL" else False
    if series_data is None:
        utils.raise_exception(
            message=f"League not exist for the league id {league_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    previous_season_id = request_body.previousSeasonId
    # get previous season details
    latest_season = None
    round_schedule_generated = True
    if previous_season_id:
        latest_season = await internal.get_season_info_from_db(previous_season_id)
        if not latest_season:
            utils.raise_exception(
                message="previous season not exist",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        season_end_date = latest_season.get("endDate")
        today_date = datetime.now().strftime("%Y-%m-%d")
        today_date_time = datetime.strptime(today_date, "%Y-%m-%d")
        end_datetime = datetime.strptime(season_end_date, "%Y-%m-%d")
        division_list = await database.get_division_info_list_for_season_from_db(
            previous_season_id
        )
        all_matches_played = True
        for division in division_list:
            division_id = division.get("_id")
            match_played = await internal.check_all_match_played(division_id)
            if not match_played:
                all_matches_played = False
            if not await internal.check_round_schedule_match_exist(division_id):
                round_schedule_generated = False
                break

        if (
            today_date_time < end_datetime
            and not all_matches_played
            and round_schedule_generated
        ):
            utils.raise_exception(
                message="You can not create new season before previous season end",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

    if not previous_season_id or not round_schedule_generated:
        return await internal.create_new_season(
            request_body, club_id, series_data.get("name"), user, booking_required
        )
    return await internal.create_new_season_from_previous(
        request_body,
        latest_season,
        previous_season_id,
        club_id,
        series_data.get("name"),
        user,
    )


@router.patch(
    path="/{league_id}/update",
    status_code=status.HTTP_200_OK,
)
async def update_league_and_division_info(
    league_id: str,
    request_body: schemas.UpdateLeagueAndDivision,
    user=Depends(staff_check_for_my_club),
):
    """
    Update League

    Args:
        league_id (str): Object id of the league
        request_body (schemas.CreateLeague): Update schema of update league
        user: Check Authenticate club user
    """
    club_id = await utils.get_club_id_from_club_staff_user(user)
    try:
        league_id = await internal.update_league_and_division_db(
            league_id=league_id, update_league=request_body, club_id=club_id
        )
        return {"_id": league_id}
    except Exception as e:
        utils.raise_exception(
            message=f"League can not be Updated: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


@router.get(
    path="/{league_id}/new_teams",
    response_model=Optional[schemas.GetRegisteredUnregisteredTeamInfo],
    status_code=status.HTTP_200_OK,
)
async def get_league_registered_unregistered_teams_info(
    league_id: str,
    user=Depends(staff_check_for_my_club),
):
    """
     GET New and Old Registered Teams
    :param league_id:
    :param user:
    :return:
    """

    league_data = await internal.get_league_full_info_from_db(league_id)
    if league_data is None:
        utils.raise_exception(
            message=f"League not exist for the league id {league_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return await internal.get_new_old_registered_team_info(league_id)
