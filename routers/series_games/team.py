from typing import Dict, Any

from fastapi import APIRouter, Depends, status

import schemas
import utils
from database import mongodb_client
from internal import (
    add_player_to_the_team_from_db,
    get_team_info_from_db,
    remove_series_games_team_from_db,
    staff_check_for_my_club,
    update_team_info,
    update_team_name_in_divisions,
    update_team_name_in_matches,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.delete(
    path="/{team_id}",
    status_code=status.HTTP_200_OK,
)
async def delete_series_games_team(team_id: str, user=Depends(staff_check_for_my_club)):
    """
    Deletes a team from the specified division in the database and returns a response.

    Args:
        team_id (str): The unique identifier of the team to be deleted.
        user (tuple, optional): A tuple containing user information obtained from the authentication token.
            Defaults to the result of the `staff_check_for_my_club` dependency.

    Returns:
        dict: A dictionary containing the status, message, and user information.
    """

    team = await remove_series_games_team_from_db(team_id=team_id)
    if team is None:
        utils.raise_exception(
            message=f"No team with id {team_id} found.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {"_id": team.get("_id")}


@router.post(path="/{team_id}/player", status_code=status.HTTP_200_OK)
async def add_new_player_to_the_team(
    team_id: str,
    request_body: schemas.PostAddPlayerInTeam,
    user=Depends(staff_check_for_my_club),
):
    """
    Add a new player to the specified team.

    Args:
        team_id (str): The unique identifier for the team.
        request_body (schemas.PostAddPlayerInTeam): The request body containing player information.
        user: A user object representing the staff member adding the player (default: None).

    Returns:
        dict: A dictionary containing the team ID and a success message if the player is added successfully.

    Raises:
        HTTPException: If no player with the specified ID is found or if no team with the specified ID is found.
    """
    player_id = request_body.playerId
    player, team = await add_player_to_the_team_from_db(
        request_body=request_body, team_id=team_id
    )
    if player is None:
        utils.raise_exception(
            message=f"No player with id {player_id} found.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    if team is None:
        utils.raise_exception(
            message=f"No team with id {team_id} found.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    return {
        "_id": f"{team_id}",
        "message": f"Player with Id: {player_id} has been successfully added to the team.",
    }


@router.patch(path="/{team_id}", status_code=status.HTTP_200_OK)
async def update_series_games_team_name(
    team_id: str,
    request_body: schemas.UpdateTeam,
    user=Depends(staff_check_for_my_club),
):
    """
    Update series games team name

    Args:
        team_id (str): ID of the team
        request_body (schemas.UpdateTeam): Dictionary containing updated team name
        user: User object
    """
    try:
        team = await get_team_info_from_db(team_id)
        if team is None or team.get("removed"):
            raise ValueError(f"No team with ID: {team_id} found.")

        players = request_body.players
        player_info = []
        if players:
            for player in players:
                if player:
                    player_info.append(player.dict(exclude=None))
        update_team: Dict[str, Any] = {"name": request_body.teamName}
        if len(player_info) > 0:
            update_team["players"] = player_info
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    await update_team_info(
                        team_id=team_id,
                        team_info=update_team,
                        session=session,
                    )
                    await update_team_name_in_divisions(
                        team_id=team_id,
                        team_name=request_body.teamName,
                        session=session,
                    )
                    await update_team_name_in_matches(
                        team_id=team_id,
                        team_name=request_body.teamName,
                        session=session,
                    )

                    return {"message": "Successfully updated team name."}

                except Exception as e:
                    session.abort_transaction()
                    utils.raise_exception(e=e)

    except ValueError as e:
        utils.raise_exception(
            status_code=status.HTTP_404_NOT_FOUND,
            message=f"{e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    except Exception:
        utils.raise_exception(
            message="Team name can not be updated.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
