from fastapi import APIRouter, Depends, HTTPException, status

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


@router.get(
    path="/{division_id}",
    response_model=schemas.GetDivision,
    status_code=status.HTTP_200_OK,
)
async def get_division_info(
    division_id: str, user=Depends(allow_all_users_for_booking)
):
    player_id = await utils.get_user_id_for_player(user)
    try:
        division_info = await internal.get_division_info_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"Division not exist or removed for the division id {division_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    season_info = await internal.get_season_info_from_db(division_info.get("seasonId"))
    settings = season_info.get("settings")
    un_schedule_time = settings.get("unscheduledTime", 0)
    division_teams = division_info.get("teams", [])
    for teams in division_teams:
        teams["paid"] = teams.get("status", "UNPAID") == "PAID"
    division_info["roundsSchedule"] = await internal.get_all_round_schedule_matches(
        division_id, un_schedule_time
    )
    if player_id:
        division_info["showPayButton"] = await internal.check_teams_admin_payment(
            division_info["teams"], player_id
        )
    division_info["_id"] = str(division_info.get("_id"))
    season_division_list = await database.get_division_info_list_for_season_from_db(
        division_info.get("seasonId")
    )
    division_info["seasonAllMatchesPlayed"] = True

    for division in season_division_list:
        season_division_id = division.get("_id")
        point_table = division.get("pointsTable")
        match_played = await internal.check_all_match_played(season_division_id)
        if not point_table or not match_played:
            division_info["seasonAllMatchesPlayed"] = False
            break
    return division_info


@router.delete(
    path="/{division_id}",
    status_code=status.HTTP_200_OK,
)
async def delete_division(division_id: str, user=Depends(staff_check_for_my_club)):
    try:
        division_info = await internal.get_division_info_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"No division with id {division_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    teams = division_info.get("teams")
    if teams:
        utils.raise_exception(
            message=f"Division can not be deleted. {len(teams)} teams exists in division",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    league_id = division_info.get("leagueId")
    division_list = await internal.get_division_info_list_from_db(league_id)
    if len(division_list) <= 1:
        utils.raise_exception(
            message="Division can not be deleted. League has only one division",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    try:
        division_info = await internal.delete_division_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"Division not exist or removed for the division id {division_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return {"_id": division_info.get("_id")}


@router.patch(
    path="/{division_id}",
    response_model=schemas.UpdateDivision,
    status_code=status.HTTP_200_OK,
)
async def update_division_info(
    division_id: str,
    request_body: schemas.UpdateDivision,
    user=Depends(staff_check_for_my_club),
):
    club_id = await utils.get_club_id_from_club_staff_user(user)
    try:
        division_info = await internal.update_division_info(
            club_id, division_id, request_body, user
        )
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"Division not exist or removed for the division id {division_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return division_info


@router.patch(path="/{division_id}/team/{team_id}", status_code=status.HTTP_200_OK)
async def update_team_paid_status_in_division(
    division_id: str,
    team_id: str,
    request_body: schemas.UpdateTeamPaidStatusInDivision,
    user=Depends(staff_check_for_my_club),
):
    """
    Update the paid status of a team within a specific division.

    Args:
        division_id (str): The unique identifier of the division in which the team belongs.
        team_id (str): The unique identifier of the team whose paid status needs to be updated.
        request_body (schemas.UpdateTeamPaidStatusInDivision): The request body containing the updated paid status.
        user (Depends): The user information obtained from the request context.

    Returns:
        dict: A dictionary containing the team's unique identifier and updated paid status.

    Raises:
        HTTPException: If there is an issue updating the team's paid status, an HTTPException is raised with
        an appropriate error message and traceback information.
    """
    request_body_paid_status = request_body.status
    division_info = await internal.update_paid_status_of_the_team_in_division_from_db(
        division_id=division_id, team_id=team_id, paid_status=request_body_paid_status
    )
    if division_info is None:
        utils.raise_exception(
            message="Unable to update team's paid status. Please check the teamId and divisionId in the request path.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return {"_id": team_id, "status": request_body_paid_status}


@router.post(
    path="/{division_id}/team",
    status_code=status.HTTP_200_OK,
)
async def add_team_to_division(
    division_id: str,
    request_body: schemas.AddDeleteTeamDivision,
    user=Depends(staff_check_for_my_club),
):
    """
    Add a team to the specified division.

    Args:
        division_id (str): The unique identifier for the division.
        request_body (schemas.PostAddPlayerInTeam): The request body containing unique identifer for the team.
        user: A user object representing the staff member adding the player (default: None).

    Returns:
        dict: A dictionary containing the success message if team added successfully.

    Raises:
        HTTPException: If no division or team with the specified ID is not found.
    """
    try:
        division_info = await internal.get_division_info_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"No division with id {division_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    team_id = request_body.teamId
    try:
        team_info = await internal.get_team_info_from_db(team_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not team_info:
        utils.raise_exception(
            message=f"No team with id {team_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    await internal.add_team_to_division(division_id, division_info, team_id)
    return {"message": "Team added successfully to the division"}


@router.delete(
    path="/{division_id}/team",
    status_code=status.HTTP_200_OK,
)
async def delete_team_to_division(
    division_id: str,
    request_body: schemas.AddDeleteTeamDivision,
    user=Depends(staff_check_for_my_club),
):
    """
    Add a team to the specified division.

    Args:
        division_id (str): The unique identifier for the division.
        request_body (schemas.PostAddPlayerInTeam): The request body containing unique identifer for the team.
        user: A user object representing the staff member adding the player (default: None).

    Returns:
        dict: A dictionary containing the success message if team added successfully.

    Raises:
        HTTPException: If no division or team with the specified ID is not found.
    """
    try:
        division_info = await internal.get_division_info_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"No division with id {division_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    team_id = request_body.teamId
    teams = division_info.get("teams")
    if not teams:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "No team exists in division"},
        )
    try:
        team_info = await internal.get_team_info_from_db(team_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not team_info:
        utils.raise_exception(
            message=f"No team with id {team_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return await internal.delete_team_from_division(division_id, team_id)


@router.post(
    path="/{division_id}/schedule",
    status_code=status.HTTP_200_OK,
)
async def schedule_matches_for_divisions(
    division_id: str,
    user=Depends(staff_check_for_my_club),
):
    """
    Schedule matches for division

    Args:
        division_id (str): The unique identifier for the division.
        user: A user object representing the staff member adding the player (default: None).

    Returns:
        dict: A dictionary containing the success message if schedule created successfully.

    Raises:
        HTTPException: If no division or team with the specified ID is not found.
    """
    try:
        division_info = await internal.get_division_info_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"No division with id {division_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    teams = division_info.get("teams")
    if teams and len(teams) == 0:
        utils.raise_exception(
            message=f"No teams available in the division: {division_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    season_info = await internal.get_season_info_from_db(division_info.get("seasonId"))
    league_data = await internal.get_league_full_info_from_db(
        division_info.get("leagueId")
    )
    teams_per_division = season_info.get("teamsPerDivision", 0)
    booking_slot_needed_per_week = teams_per_division // 2
    match_type = season_info.get("matchType")
    if await internal.check_round_schedule_match_exist(division_id):
        utils.raise_exception(
            message="Round Schedule Matches already exists",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    await internal.check_season_duration_for_round_schedule_matches(
        division_id, division_info, season_info
    )

    return await internal.generate_round_schedule_matches_for_division(
        division_info,
        match_type,
        league_data,
        booking_slot_needed_per_week,
    )


@router.post(
    path="/{division_id}/sendpaymentnotification",
    status_code=status.HTTP_200_OK,
)
async def send_notification_to_all_unpaid_team(
    division_id: str, user=Depends(staff_check_for_my_club)
):
    """
    Send notification to all admin of unpaid  team.

    Args:
        division_id (str): The unique identifier for the division.
        user: A user object representing the staff member adding the player (default: None).

    Returns:
        dict: A dictionary containing the success message if team added successfully.

    Raises:
        HTTPException: If no division or team with the specified ID is not found.
    """
    try:
        division_info = await internal.get_division_info_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"No division with id {division_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    teams = division_info.get("teams")
    if not teams:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "No team exists in division"},
        )
    return await internal.send_notification_to_division_team(division_info)


@router.post(
    path="/{division_id}/team/{team_id}/sendpaymentnotification",
    status_code=status.HTTP_200_OK,
)
async def send_notification_to_a_single_unpaid_team(
    division_id: str, team_id: str, user=Depends(staff_check_for_my_club)
):
    """
    Send notification to all admin of unpaid  team.

    Args:
        division_id (str): The unique identifier for the division.
        team_id (str): The  unique identifier for the team
        user: A user object representing the staff member adding the player (default: None).

    Returns:
        dict: A dictionary containing the success message if team added successfully.

    Raises:
        HTTPException: If no division or team with the specified ID is not found.
    """
    try:
        division_info = await internal.get_division_info_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"No division with id {division_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    teams = division_info.get("teams")
    if not teams:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "No team exists in division"},
        )
    try:
        team_info = await internal.get_team_info_from_db(team_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not team_info:
        utils.raise_exception(
            message=f"No team with id {team_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return await internal.send_notification_to_division_single_team(
        division_info, team_id
    )


@router.get(
    path="/{division_id}/team/{team_id}/payment",
    response_model=schemas.NotificationChannelSeriesGame,
    status_code=status.HTTP_200_OK,
)
async def get_payment_payload_for_a_single_unpaid_team(
    division_id: str, team_id: str, user=Depends(allow_all_users_for_booking)
):
    """
    Send notification to all admin of unpaid  team.

    Args:
        division_id (str): The unique identifier for the division.
        team_id (str): The  unique identifier for the team
        user: A user object representing the staff member adding the player (default: None).

    Returns:
        dict: A dictionary containing the success message if team added successfully.

    Raises:
        HTTPException: If no division or team with the specified ID is not found.
    """
    try:
        division_info = await internal.get_division_info_from_db(division_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not division_info:
        utils.raise_exception(
            message=f"No division with id {division_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    teams = division_info.get("teams")
    if not teams:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "No team exists in division"},
        )
    try:
        team_info = await internal.get_team_info_from_db(team_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not team_info:
        utils.raise_exception(
            message=f"No team with id {team_id} found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return await internal.get_payment_for_division_single_team(division_info, team_id)
