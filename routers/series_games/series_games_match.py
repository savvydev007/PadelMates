from typing import List, Optional

from fastapi import APIRouter, Depends, status

import database
import internal
import schemas
import utils
from internal import (
    allow_all_users_for_booking,
    get_division_info_from_db,
    get_division_info_list_from_db,
    get_league_full_info_from_db,
    get_reschedule_options_from_db,
    get_season_info_from_db,
    get_series_games_matches_for_divisions,
    reschedule_series_games_match,
    staff_check_for_my_club,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


async def check_if_the_league_belongs_to_the_club(league_info: dict, club_id: str):
    if league_info["clubId"] != club_id:
        utils.raise_exception(
            status_code=status.HTTP_403_FORBIDDEN,
            message="You don't have the permission!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


@router.get(path="/", status_code=status.HTTP_200_OK)
async def get_series_games_matches(
    league_id: Optional[str] = None,
    season_id: Optional[str] = None,
    division_id: Optional[str] = None,
    skip: Optional[int] = 0,
    limit: Optional[int] = 0,
    ascending: Optional[bool] = True,
    user=Depends(staff_check_for_my_club),
):
    """
    Endpoint to retrieve series games matches.

    Args:
        league_id (str): ID of the league
        season_id (str): ID of the season
        division_id (str): ID of the division
        skip (int): Number of documents to skip, for pagination
        limit (int): Page size, for pagination
        ascending (bool): sort match ascending order or descending order.
        user: Authenticate club user

    Returns:
        list[dict]: A list of dictionaries of series games matches
    """

    club_id = await utils.get_club_id_from_club_staff_user(user)

    league_info = None
    division_info_list = []

    if division_id:
        division_info = await get_division_info_from_db(division_id)
        if division_info:
            division_info["_id"] = str(division_info["_id"])
            league_info = await get_league_full_info_from_db(division_info["leagueId"])
            await check_if_the_league_belongs_to_the_club(league_info, club_id)
            division_info_list.append(division_info)

    if not league_info and season_id:
        season_info = await get_season_info_from_db(season_id)
        if season_info:
            league_info = await get_league_full_info_from_db(season_info["leagueId"])
            await check_if_the_league_belongs_to_the_club(league_info, club_id)
            division_info_list = (
                await database.get_division_info_list_for_season_from_db(season_id)
            )

    if not league_info and league_id:
        league_info = await get_league_full_info_from_db(league_id)
        if league_info:
            await check_if_the_league_belongs_to_the_club(league_info, club_id)
            division_info_list = await get_division_info_list_from_db(league_id)

    if not league_info:
        utils.raise_exception(
            message="At least one of the IDs must be valid.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    division_ids: List[str] = []
    division_id_info_map = {}
    for division_info in division_info_list:
        division_id = division_info["_id"]
        if division_id:
            division_ids.append(division_id)
            division_id_info_map[division_id] = division_info

    series_games_matches = await get_series_games_matches_for_divisions(
        division_ids, skip, limit, ascending
    )
    season_id_info_map = {}
    for series_games_match in series_games_matches:
        series_games_match["leagueName"] = league_info["name"] if league_info else None
        series_games_match["divisionName"] = division_id_info_map[
            series_games_match["divisionId"]
        ]["name"]

        season_id = division_id_info_map[series_games_match["divisionId"]]["seasonId"]
        if season_id and season_id not in season_id_info_map:
            season_id_info_map[season_id] = await get_season_info_from_db(season_id)

        season_info = season_id_info_map[season_id] if season_id else None
        series_games_match["seasonStartDate"] = (
            season_info["startDate"] if season_info else None
        )
        series_games_match["seasonEndDate"] = (
            season_info["endDate"] if season_info else None
        )

    return series_games_matches


@router.post(
    path="/{matchId}/reschedule",
    status_code=status.HTTP_200_OK,
)
async def reschedule_match(
    matchId: str,
    request_body: schemas.POSTReScheduleMatch,
    user=Depends(allow_all_users_for_booking),
):
    """
    Endpoint to reschedule a specific series game match.

    Args:
        matchId (str): The ID of the series game match to be rescheduled.
        request_body (schemas.POSTReScheduleMatch): Request body containing the new booking ID.
        user: The user object obtained from the dependency function.

    Returns:
        dict: A dictionary containing status information and the rescheduled match details.

    Raises:
        HTTPException: If the match cannot be rescheduled due to invalid booking ID or category mismatch.
    """
    new_booking_id = await reschedule_series_games_match(
        match_id=matchId, new_booking_id=request_body.newBookingId
    )

    if new_booking_id is None:
        utils.raise_exception(
            message="Cannot reschedule the match. The provided booking ID does not belong to category 'series game extra'",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return {
        "_id": matchId,
        "bookingId": new_booking_id,
        "message": "Match has been successfully rescheduled.",
    }


@router.get(
    path="/{matchId}/rescheduleoptions",
    response_model=schemas.GetRescheduleoptions,
    status_code=status.HTTP_200_OK,
)
async def get_match_reschedule_options(
    matchId: str,
    user=Depends(allow_all_users_for_booking),
):
    """
    Endpoint to retrieve rescheduling options for a specific series game match.

    Args:
        matchId (str): The ID of the series game match for which rescheduling options are sought.
        user: The user object obtained from the dependency function.

    Returns:
        dict: A dictionary containing available rescheduling options in the 'availableTimes' field.

    Raises:
        HTTPException: If no available rescheduling times are found for the match.
    """
    available_times_from_db = await get_reschedule_options_from_db(match_id=matchId)

    if available_times_from_db is None:
        utils.raise_exception(
            message="No available times found for rescheduling the match.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "availableTimes": available_times_from_db,
    }


@router.post(
    path="/{matchId}/schedule_without_booking",
    status_code=status.HTTP_200_OK,
)
async def schedule_match_without_booking(
    matchId: str,
    request_body: schemas.POSTScheduleMatchWithoutBooking,
    user=Depends(allow_all_users_for_booking),
):
    """
    Endpoint to reschedule a specific series game match.

    Args:
        matchId (str): The ID of the series game match to be rescheduled.
        request_body (schemas.POSTReScheduleMatch): Request body containing the new booking ID.
        user: The user object obtained from the dependency function.

    Returns:
        dict: A dictionary containing status information and the rescheduled match details.

    Raises:
        HTTPException: If the match cannot be rescheduled due to invalid booking ID or category mismatch.
    """
    series_match_info = await internal.get_series_match_from_db(matchId)
    if series_match_info is None:
        utils.raise_exception(
            message=f"Series match not exist for the match id {matchId}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    division_id = series_match_info.get("divisionId", "")
    division_info = await internal.get_division_info_from_db(division_id)
    league_info = await internal.get_league_full_info_from_db(
        division_info.get("leagueId")
    )
    league_type = league_info.get("leagueType", "NORMAL")
    if league_type == "NORMAL":
        utils.raise_exception(
            message="Need a court booking for this match",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    match_length = division_info.get("matchLength", 60)
    update_series_match = await internal.schedule_series_games_match_without_booking(
        matchId, request_body.start_datetime, match_length
    )
    if not update_series_match:
        utils.raise_exception(
            message="Match can not be scheduled",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return {
        "message": "Match has been successfully rescheduled.",
    }
