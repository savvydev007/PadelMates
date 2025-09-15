from typing import Any, Dict, List

import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def get_team_league_list_from_db(league_id: str):
    """Fetches team list for a league
    Args:
        league_id (str):  Unique id of the league
    Returns:
        List: List of team info of league in the form of a dict
    """

    try:
        search_filter: Dict[str, Any] = {
            "leagueId": league_id,
            "removed": {"$ne": True},
        }

        team_list = list(
            mongodb_client[DBInfo.database][CollInfo.team].find(search_filter)
        )

        for team in team_list:
            team["_id"] = str(team["_id"])
            team["createdAt"] = team.get("createdAt").isoformat()

        return team_list
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_assigned_team(league_id: str):
    """Fetches team list for a league which are already assigned to a division
    Args:
        league_id (str):  Unique id of the league
    Returns:
        List: List of team info of league in the form of a dict
    """
    pipeline: List[Dict[str, Any]] = [
        {"$match": {"leagueId": league_id, "removed": {"$ne": True}}},
        {"$unwind": "$teams"},
        {"$group": {"_id": "$teams.teamId"}},
    ]
    teams_data = list(
        mongodb_client[DBInfo.database][CollInfo.division].aggregate(pipeline)
    )
    team_ids = [team["_id"] for team in teams_data]
    return team_ids
