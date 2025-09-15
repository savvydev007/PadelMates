from fastapi import APIRouter, Depends, HTTPException, status

import database
import internal
import schemas
import utils
from database import mongodb_client
from internal.authentication.role_check import staff_check_for_my_club
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.post(
    path="/{season_id}/schedule",
    status_code=status.HTTP_200_OK,
)
async def schedule_matches_for_season_divisions(
    season_id: str,
    user=Depends(staff_check_for_my_club),
):
    """
    Schedule matches for all divisions for a season

    Args:
        season_id (str): The unique identifier for the season.
        user: A user object representing the staff member adding the player (default: None).

    Returns:
        dict: A dictionary containing the success message if schedule created successfully.

    Raises:
        HTTPException: If no division or team with the specified ID is not found.
    """

    season_data = await internal.get_season_info_from_db(season_id)
    if season_data is None:
        utils.raise_exception(
            message=f"Season not exist for the season id {season_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    league_id = season_data.get("leagueId")
    match_type = season_data.get("matchType")
    teams_per_division = season_data.get("teamsPerDivision", 0)
    teams_moves_up = season_data.get("promotionTeamsCount", 0)
    teams_move_down = season_data.get("relegationTeamsCount", 0)
    minimum_number_of_team = teams_moves_up + teams_move_down
    booking_slot_needed_per_week = teams_per_division // 2

    league_data = await internal.get_league_full_info_from_db(league_id)
    if league_data is None:
        utils.raise_exception(
            message=f"League not exist for the league id {league_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    league_type = league_data.get("leagueType", "NORMAL")
    booking_required = True if league_type == "NORMAL" else False
    division_list = await database.get_division_info_list_for_season_from_db(season_id)
    if not division_list:
        utils.raise_exception(
            message=f"No division exist for the season id {season_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    for division in division_list:
        division_id = division.get("_id")
        division_info = await internal.get_division_info_from_db(division_id)
        if not division_info:
            utils.raise_exception(
                message=f"Division with division: {division_id} not found",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        teams = division_info.get("teams")
        if not teams:
            utils.raise_exception(
                message=f"No teams available in the division: {division_id}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        if teams and len(teams) < minimum_number_of_team:
            utils.raise_exception(
                message=f"Available teams is {len(teams)}, minimum team Per division should be: {minimum_number_of_team}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        if len(teams) > teams_per_division:
            utils.raise_exception(
                message=f"Available teams is {len(teams)}, maximum team Per division should be: {teams_per_division}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        unpaid_teams = [
            team.get("teamId") for team in teams if team.get("status") == "UNPAID"
        ]
        if unpaid_teams:
            utils.raise_exception(
                message=f"All team has not paid yet for division: {division_id}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        if await internal.check_round_schedule_match_exist(division_id):
            utils.raise_exception(
                message=f"Round Schedule Matches already exists for division: {division_id}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        if booking_required:
            await internal.check_season_duration_for_round_schedule_matches(
                division_id, division_info, season_data
            )

    for division in division_list:
        division_id = division.get("_id")
        division_info = await internal.get_division_info_from_db(division_id)
        try:
            await internal.generate_round_schedule_matches_for_division(
                division_data=division_info,
                match_type=match_type,
                league_data=league_data,
                booking_slot_needed_per_week=booking_slot_needed_per_week,
            )
        except HTTPException as e:
            utils.raise_exception(
                message=f"Round Schedule can not be generated: {e}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

    return {
        "message": f"Rounds successfully generated for season with ID: {season_id}",
    }


@router.delete(path="/{season_id}", status_code=status.HTTP_200_OK)
async def delete_season(season_id: str, user=Depends(staff_check_for_my_club)):
    try:
        season = await internal.get_season_info_from_db(season_id)
        if season is None or season.get("removed"):
            raise ValueError(f"No season with ID: {season_id} found.")

        season_status = await internal.check_season_status(
            season_start=season.get("startDate"), season_end=season.get("endDate")
        )
        if season_status != "Upcoming":
            raise Exception("Season can not be deleted.")

        league_id = season.get("leagueId", "")
        season_list = await internal.get_season_list_full_info_from_db(league_id)
        if len(season_list) <= 1:
            await internal.soft_delete_league_and_related_entities(league_id)
        else:
            await internal.remove_season_and_related_entities(season_id)

        return {"message": f"Successfully deleted season with ID: {season_id}."}

    except ValueError as e:
        utils.raise_exception(
            status_code=status.HTTP_404_NOT_FOUND,
            message=f"{e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    except Exception:
        utils.raise_exception(
            message="Season can not be deleted.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


@router.delete(path="/{season_id}/unschedule", status_code=status.HTTP_200_OK)
async def unschedule_match_for_season(
    season_id: str, user=Depends(staff_check_for_my_club)
):
    try:
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                season = await internal.get_season_info_from_db(season_id)
                if not season:
                    raise ValueError(f"No season with ID: {season_id} found.")

                season_division_ids = await internal.get_division_ids_from_db(
                    filter={"seasonId": season_id}, session=session
                )
                if not season_division_ids:
                    raise ValueError(
                        f"No division found for the season with ID: {season_id}"
                    )

                await internal.remove_divisions_matches(
                    season_division_ids, session=session
                )
                await internal.remove_point_table_info_from_divisions(
                    season_division_ids, session=session
                )

                return {
                    "message": f"Successfully deleted scheduled matches and point tables data from season with ID: {season_id}."
                }
    except ValueError as e:
        utils.raise_exception(
            status_code=status.HTTP_404_NOT_FOUND,
            message=f"{e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    except Exception:
        utils.raise_exception(
            message="Season can not be deleted.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


@router.patch(
    path="/{season_id}",
    status_code=status.HTTP_200_OK,
)
async def update_league_info(
    season_id: str,
    request_body: schemas.UpdateSeason,
    user=Depends(staff_check_for_my_club),
):
    """
    Create League

    Args:
        season_id (str): Object id of the season
        request_body (schemas.CreateLeague): Update schema of update league
        user: Check Authenticate club user
    """
    club_id = await utils.get_club_id_from_club_staff_user(user)
    return await internal.update_league_season(
        season_id=season_id, update_season=request_body, club_id=club_id, user=user
    )
