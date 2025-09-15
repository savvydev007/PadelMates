from typing import Optional, Union

from bson import ObjectId
from fastapi import status
from pymongo import ReturnDocument

import database
import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from internal.series_games.division import get_division_info_list_from_db
from internal.series_games.season import get_season_list_full_info_from_db


async def create_league_db(
    league_data: Union[schemas.League, schemas.DraftLeague], session
):
    try:
        return mongodb_client[DBInfo.database][CollInfo.league].insert_one(
            league_data.dict(), session=session
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_league_full_info_from_db(league_id: Optional[str]):  # -> Optional[Dict]:
    """Fetches the League info from db

    Args:
        league_id (str):  Unique id of the league in mongodb

    Returns:
        Dict: All info of league in the form of a dict
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.league].find_one(
            {"_id": ObjectId(league_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_new_old_registered_team_info(league_id: str):
    try:
        assigned_team_ids = await database.get_all_assigned_team(league_id)
        league_teams = await database.get_team_league_list_from_db(league_id)
        new_registered_team = []
        old_registered_team = []
        for team in league_teams:
            if team.get("_id") in assigned_team_ids:
                old_registered_team.append(team)
            else:
                new_registered_team.append(team)
        return {
            "new": new_registered_team,
            "old": old_registered_team,
        }
    except Exception as e:
        utils.raise_exception(
            message=f"Error occurred while getting league old and registered teams info: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


async def get_league_list_full_info_from_db(club_id: str):
    """Fetches the League info from db for a club

    Args:
        club_id (str):  Unique id of the club

    Returns:
        List: List of league info of league in the form of a dict
    """

    try:
        league_list = list(
            mongodb_client[DBInfo.database][CollInfo.league].find(
                {"clubId": club_id, "removed": {"$ne": True}}
            )
        )
        for league in league_list:
            league["_id"] = str(league.get("_id"))
        return league_list
    except Exception as e:
        utils.raise_exception(e=e)


async def update_league_and_division_db(
    league_id: str, update_league: schemas.UpdateLeagueAndDivision, club_id
):
    try:
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    # Create db object for creating league
                    update_league_data = {
                        "name": update_league.name if update_league.name else None,
                        "informationText": update_league.informationText
                        if update_league.informationText
                        else None,
                        "rulesText": update_league.rulesText
                        if update_league.rulesText
                        else None,
                        "profilePic": update_league.profilePic
                        if update_league.profilePic
                        else None,
                    }
                    filtered_update_league_data = {
                        key: value
                        for key, value in update_league_data.items()
                        if value is not None
                    }

                    mongodb_client[DBInfo.database][
                        CollInfo.league
                    ].find_one_and_update(
                        {"_id": ObjectId(league_id)},
                        {"$set": filtered_update_league_data},
                        return_document=ReturnDocument.AFTER,
                        session=session,
                    )
                    season = update_league.season
                    if season:
                        season_id = season.id
                        if season_id:
                            season_update_date = {
                                "registrationStartDate": season.registrationStartDate
                                if season.registrationStartDate
                                else None,
                                "registrationEndDate": season.registrationEndDate
                                if season.registrationEndDate
                                else None,
                            }
                            filtered_update_season_data = {
                                key: value
                                for key, value in season_update_date.items()
                                if value is not None
                            }
                            mongodb_client[DBInfo.database][
                                CollInfo.season
                            ].find_one_and_update(
                                {"_id": ObjectId(season_id)},
                                {"$set": filtered_update_season_data},
                                return_document=ReturnDocument.AFTER,
                                session=session,
                            )

                    divisions = update_league.divisions
                    if divisions:
                        for division in divisions:
                            if division:
                                division_id = division.id
                                update_division_data = {
                                    "name": division.name if division.name else None,
                                    "pricePerTeam": division.pricePerTeam
                                    if division.pricePerTeam
                                    else None,
                                    "levelRange": division.levelRange.dict()
                                    if division.levelRange
                                    else None,
                                }
                                filtered_update_division_data = {
                                    key: value
                                    for key, value in update_division_data.items()
                                    if value is not None
                                }
                                mongodb_client[DBInfo.database][
                                    CollInfo.division
                                ].find_one_and_update(
                                    {"_id": ObjectId(division_id)},
                                    {"$set": filtered_update_division_data},
                                    return_document=ReturnDocument.AFTER,
                                    session=session,
                                )
                    return league_id
                except ValueError as e:
                    session.abort_transaction()
                    raise ValueError(f"{e}")
                except Exception as e:
                    session.abort_transaction()
                    utils.raise_exception(e=e)

    except ValueError as e:
        raise ValueError(f"{e}")
    except Exception as e:
        utils.raise_exception(e=e)


async def soft_delete_league_and_related_entities(league_id: str):
    """Soft delete a league
    Args:
        league_id (str):  Unique id of the league
    Returns:
        schemas.POSTResponse
    """

    try:
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    mongodb_client[DBInfo.database][CollInfo.league].update_one(
                        {"_id": ObjectId(league_id)},
                        {"$set": {"removed": True}},
                        session=session,
                    )

                    divisions = await get_division_info_list_from_db(
                        league_id=league_id
                    )

                    seasons = await get_season_list_full_info_from_db(
                        league_id=league_id
                    )
                    division_ids = [str(division["_id"]) for division in divisions]
                    season_ids = [str(season["_id"]) for season in seasons]

                    await internal.remove_league_teams_from_db(league_id, session)

                    await internal.remove_league_seasons_from_db(league_id, session)

                    await internal.remove_league_divisions_from_db(league_id, session)

                    await internal.remove_league_matches_from_db(league_id, session)

                    club_activity_records = (
                        await internal.get_all_activity_records_for_division_and_season(
                            season_ids, division_ids, session
                        )
                    )
                    await internal.remove_bookings_activity_for_series_division(
                        [activity.get("_id") for activity in club_activity_records],
                        session,
                    )
                except Exception as e:
                    session.abort_transaction()
                    utils.raise_exception(e=e)
    except Exception as e:
        utils.raise_exception(e=e)
