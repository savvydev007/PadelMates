from typing import Any, Dict, Optional, Union

from bson import ObjectId
from pymongo.client_session import ClientSession

import database
import internal
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from schemas import PostAddPlayerInTeam


async def remove_series_games_team_from_db(team_id: str):
    """
    Removes a team from the specified division in the database and marks the team as removed.

    Args:
        team_id (str): The unique identifier of the team to be removed.

    Returns:
        dict or None: A dictionary containing the updated team information after removal, or None if the team
        was not found.
    """

    try:
        team = mongodb_client[DBInfo.database][CollInfo.team].find_one_and_update(
            {"_id": ObjectId(team_id), "removed": {"$ne": True}},
            {"$set": {"removed": True}},
        )
        # TODO: remove team from division of a particular league
        if team:
            divisions_for_team = list(
                mongodb_client[DBInfo.database][CollInfo.division].find(
                    {
                        "teams": {"$elemMatch": {"teamId": team_id}},
                        "removed": {"$ne": True},
                    },
                    {"_id": 1},
                )
            )
            division_ids = [division.get("_id") for division in divisions_for_team]
            round_schedule_match_map = {
                round_schedule_match["divisionId"]: round_schedule_match
                for round_schedule_match in list(
                    mongodb_client[DBInfo.database][CollInfo.match].find(
                        {
                            "divisionId": {"$in": division_ids},
                            "removed": {"$ne": True},
                        }
                    )
                )
            }
            division_ids_not_in_round_schedule_match_map = list(
                set(division_ids) - set(round_schedule_match_map.keys())
            )
            mongodb_client[DBInfo.database][CollInfo.division].update_many(
                {
                    "_id": {"$in": division_ids_not_in_round_schedule_match_map},
                    "removed": {"$ne": True},
                },
                {"$pull": {"teams": {"teamId": team_id}}},
            )
        return team
    except Exception as e:
        utils.raise_exception(e=e)


async def add_player_to_the_team_from_db(
    request_body: PostAddPlayerInTeam, team_id: str
):
    """
    Add a player to the team in the database based on the provided request body and team ID.

    Args:
        request_body (PostAddPlayerInTeam): The request body containing player information.
        team_id (str): The unique identifier for the team.

    Returns:
        Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]]]: A tuple containing player data dictionary and team data dictionary.

    Raises:
        HTTPException: If there is an error while adding the player to the team in the database.
    """
    player_id = request_body.playerId
    is_admin = request_body.isAdmin
    try:
        player = mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"_id": ObjectId(player_id)},
        )

        team = None
        if player:
            player_data_dict: Dict[str, str] = dict()
            profile_pic = request_body.profilePic
            profile_pic_thumb = request_body.profilePicThumb
            name = request_body.name
            personal_number = request_body.personalNumber
            email = request_body.email
            phone_number = request_body.phoneNumber

            player_data_dict["playerId"] = player_id

            if profile_pic:
                player_data_dict["profilePic"] = profile_pic
            else:
                player_data_dict["profilePic"] = player.get("profilePic", "")

            if profile_pic_thumb:
                player_data_dict["profilePicThumb"] = profile_pic_thumb
            else:
                player_data_dict["profilePicThumb"] = player.get("profilePicThumb", "")

            if name:
                player_data_dict["name"] = name
            else:
                player_data_dict["name"] = player.get("name", "")

            if personal_number:
                player_data_dict["personalNumber"] = personal_number
            else:
                player_data_dict["personalNumber"] = ""

            if email:
                player_data_dict["email"] = email
            else:
                player_data_dict["email"] = player.get("email", "")

            if phone_number:
                player_data_dict["phoneNumber"] = phone_number
            else:
                player_data_dict["phoneNumber"] = player.get("phone", "")

            to_update: Dict[str, Union[str, dict]] = {
                "$push": {"players": player_data_dict}
            }
            if is_admin:
                to_update["$set"] = {"adminId": player_id}

            team = mongodb_client[DBInfo.database][CollInfo.team].find_one_and_update(
                {"_id": ObjectId(team_id), "removed": {"$ne": True}},
                to_update,
            )
        return player, team
    except Exception as e:
        utils.raise_exception(e=e)


async def get_team_info_from_db(team_id: str):
    """Fetches the series team info list from db

    Args:
        team_id (str):  Object id of in team

    Returns:
        Dict: Info of team in the form of a dict
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.team].find_one(
            {"_id": ObjectId(team_id)}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_team_list_from_db(league_id: str, preferred_division_level: int):
    """Fetches team list for a league with preferred division level

    Args:
        league_id (str):  Unique id of the league
        preferred_division_level(int): preferred division level
    Returns:
        List: List of team info of league in the form of a dict
    """

    try:
        search_filter: Dict[str, Any] = {
            "leagueId": league_id,
            "removed": {"$ne": True},
        }
        if preferred_division_level:
            search_filter["preferredDivisionLevel"] = preferred_division_level
        team_list = list(
            mongodb_client[DBInfo.database][CollInfo.team].find(search_filter)
        )
        latest_season = await internal.get_latest_season_of_league(league_id)
        previous_season_id = str(latest_season.get("_id"))
        division_teams = await get_division_team_list_for_season(previous_season_id)
        for team in team_list:
            team_id = str(team.get("_id"))
            team["_id"] = team_id
            team["createdAt"] = team.get("createdAt").isoformat()
            if team_id in division_teams:
                team["isAdded"] = True
            else:
                team["isAdded"] = False
        return team_list
    except Exception as e:
        utils.raise_exception(e=e)


async def get_team_list_by_id(team_ids: list):
    """Fetches the series team info list from db

    Args:
        team_ids (list):  List Object id of in team
    Returns:
        Dict: Info of team in the form of a dict
    """
    team_object_ids = [ObjectId(team_id) for team_id in team_ids]
    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.team].find(
                {"_id": {"$in": team_object_ids}, "removed": {"$ne": True}}
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_player_list_info_for_division_teams(team_list: list):
    """Fetches the series team info list from db

    Args:
        team_list (list):  List of team
    Returns:
        Dict: Info of player info in the form of a dict
    """
    try:
        player_ids = set()
        for team in team_list:
            player_list = team.get("players")
            for player in player_list:
                player_ids.add(ObjectId(player.get("playerId")))
        player_infos = await database.get_players_info_for_notification_by_mongodb_ids(
            player_ids=list(player_ids)
        )
        player_info_dict = {
            str(player_info.get("userId")): player_info for player_info in player_infos
        }
        return player_info_dict
    except Exception as e:
        utils.raise_exception(e=e)


async def get_division_team_list_for_season(season_id: str):
    """Fetches get all teams which are already added to a divisions

    Args:
        season_id (str):  Unique id of the season
    Returns:
        List: List of team id
    """

    try:
        team_list = list(
            mongodb_client[DBInfo.database][CollInfo.division].aggregate(
                [
                    {"$match": {"seasonId": season_id}},
                    {"$unwind": "$teams"},
                    {"$project": {"_id": 0, "teams": 1}},
                ]
            )
        )
        team_ids = []
        for team in team_list:
            team_dict = team.get("teams")
            team_ids.append(team_dict.get("teamId"))
        return team_ids
    except Exception as e:
        utils.raise_exception(e=e)


async def remove_league_teams_from_db(
    league_id: str, session: Optional[ClientSession] = None
):
    """
    Removes the teams from the database that contains the league_id.

    Args:
        league_id (str): The unique identifier of the league.
        session (ClientSession): The session to use for the database transaction.

    Returns:
        dict or None: A dictionary containing the updated team information after removal, or None if the team
        was not found.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.team].update_many(
            {"leagueId": league_id},
            {"$set": {"removed": True}},
            session=session,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_team_info(
    team_id: str, team_info: Dict[str, Any], session: Optional[ClientSession] = None
):
    try:
        mongodb_client[DBInfo.database][CollInfo.team].update_one(
            {"_id": ObjectId(team_id)}, {"$set": team_info}, session=session
        )
    except Exception as e:
        utils.raise_exception(e=e)
