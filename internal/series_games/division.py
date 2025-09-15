import math
import random
from datetime import datetime, timedelta
from typing import Any, List, Optional, Union

import pymongo
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ReturnDocument
from pymongo.client_session import ClientSession
from sendgrid import Bcc, From, Mail, SendGridAPIClient, To

import database
import internal
import schemas
import utils
from configs import config_loader
from CONSTANTS import CANCELLATION_FEE, PAYMENT_STATUS_TYPE, CollInfo, DBInfo
from database import mongodb_client
from internal.activity.booking import create_booking_for_league
from log import logger


async def total_weeks_rounds(
    total_team: int, match_per_week_per_team: int, match_type: str
):
    total_leg = 2 if match_type == "Double" else 1
    total_round = total_team if total_team % 2 == 1 else total_team - 1
    total_week_need = math.ceil((total_round * total_leg) / match_per_week_per_team)
    return total_week_need


async def total_match(total_team: int, match_type: str):
    total_leg = 2 if match_type == "Double" else 1
    total_matches = (total_team * (total_team - 1) * total_leg) // 2
    return total_matches


async def total_weeks_rounds_float(
    total_team: int, match_per_week_per_team: int, match_type: str
):
    total_leg = 2 if match_type == "Double" else 1
    total_round = total_team if total_team % 2 == 1 else total_team - 1
    total_week_need = (total_round * total_leg) / match_per_week_per_team
    return total_week_need


async def check_booking_slot_for_league_divisions(
    booking_slot: List[Optional[schemas.BookedCourtsTimes]],
    teams_per_division: int,
    matches_per_team_per_week: int,
    division_name: str,
):
    """Check division booking court times slots is exactly same as total_matches per week
    Args:
        booking_slot: list of booking slots per weeks
        teams_per_division: total teams per division
        matches_per_team_per_week: total matches per team per division
        division_name: name of division
    Returns:
        bool: return true if booking court slots equals to total matches per week
    """
    if not division_name:
        division_name = ""
    total_slot_in_divisions = 0
    for book_court_time in booking_slot:
        weekday = book_court_time.weekday if book_court_time else []
        weekday_slots = book_court_time.weekdaySlots if book_court_time else []
        total_slot_in_divisions += len(weekday) * len(weekday_slots)

    required_slots = (teams_per_division // 2) * matches_per_team_per_week
    if total_slot_in_divisions != required_slots:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"total slots doesn't match for division{division_name}, required: {required_slots}"
            },
        )


# async def find_first_N_slots(start_date, book_slots : List[Optional[schemas.BookedCourtsTimes]], remaining_slots):
#     slots = []
#     for book_slot in book_slots:
#         for week in book_slot.weekday:
#             for week_slot in book_slot.weekdaySlots:
#                 slots.append(
#                     schemas.BookedCourtsTimes(
#                         courtId=book_slot.courtId,
#                         weekday=[week],
#                         weekdaySlots=[week_slot]
#                     )
#                 )
#
#     occurrences = []
#
#     # Convert the start_date to a datetime object
#     start_datetime = datetime.strptime(start_date, "%Y-%m-%d")
#
#     # Create a mapping of weekdays to their corresponding numbers (0 = Monday, 1 = Tuesday, ..., 6 = Sunday)
#     weekdays_mapping = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5, "Sun": 6}
#
#
#     for booking_time in slots:
#         days = booking_time.weekday[0]
#         times = booking_time.
#
#         # Find the earliest day and time combination
#         earliest_day = min(weekdays_mapping[day] for day in days)
#         earliest_time = min(times, key=lambda t: datetime.strptime(t, "%H:%M").time())
#
#         # Calculate the next occurrence of the specified weekday and time after the start_date
#         next_occurrence = start_datetime + timedelta(days=(earliest_day - start_datetime.weekday() + 7) % 7)
#         next_occurrence = datetime.combine(next_occurrence.date(), datetime.strptime(earliest_time, "%H:%M").time())
#
#         # Add it to the list of occurrences
#         occurrences.append(next_occurrence)
#
#         # If we have found the desired number of occurrences, break from the loop
#         if len(occurrences) == num_occurrences:
#             break
#
#     return occurrences


async def create_division_db(
    division_data: Union[schemas.Division, schemas.DraftDivision], session
):
    try:
        return mongodb_client[DBInfo.database][CollInfo.division].insert_one(
            division_data.dict(), session=session
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_division_info_list_from_db(league_id: str):
    """Fetches the division info list from db

    Args:
        league_id (str):  league id in division

    Returns:
        List: All info of division list in the form of a dict
    """

    try:
        division_list = list(
            mongodb_client[DBInfo.database][CollInfo.division]
            .find({"leagueId": league_id, "removed": {"$ne": True}})
            .sort([("level", pymongo.ASCENDING), ("subLevel", pymongo.ASCENDING)])
        )
        for division in division_list:
            division["_id"] = str(division.get("_id"))
        return division_list
    except Exception as e:
        utils.raise_exception(e=e)


async def get_division_info_from_db(division_id: str):
    """Fetches the division info list from db

    Args:
        division_id (str):  Object id of in division

    Returns:
        Dict: Info of division in the form of a dict
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.division].find_one(
            {"_id": ObjectId(division_id), "draft": False}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_division_ids_from_db(
    filter: dict, session: Optional[ClientSession] = None
):
    try:
        division_ids = list(
            mongodb_client[DBInfo.database][CollInfo.division].find(
                filter, {"_id": 1}, session=session
            )
        )
        return [str(division_id["_id"]) for division_id in division_ids]

    except Exception as e:
        utils.raise_exception(e=e)


async def delete_division_from_db(division_id: str):
    """Soft delete the division info list from db

    Args:
        division_id (str):  Object id of in division

    Returns:
        Dict: Info of division in the form of a dict
    """

    try:
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    division_info = mongodb_client[DBInfo.database][
                        CollInfo.division
                    ].find_one_and_update(
                        {"_id": ObjectId(division_id), "removed": {"$ne": True}},
                        {"$set": {"removed": True}},
                        session=session,
                    )
                    if not division_info:
                        return None
                    division_id = division_info.get("_id")
                    await internal.remove_bookings_for_series_division(
                        division_id, session
                    )
                    return division_info
                except Exception as e:
                    session.abort_transaction()
                    utils.raise_exception(e=e)
    except Exception as e:
        utils.raise_exception(e=e)


async def remove_season_divisions_and_related_entities(
    season_id: str, session: Optional[ClientSession] = None
):
    try:
        mongodb_client[DBInfo.database][CollInfo.division].update_many(
            {"seasonId": season_id}, {"$set": {"removed": True}}, session=session
        )

        division_ids = await get_division_ids_from_db(
            filter={"seasonId": season_id}, session=session
        )
        await internal.remove_divisions_matches(
            division_ids=division_ids, session=session
        )
        await internal.remove_divisions_bookings(
            division_ids=division_ids, session=session
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_division_info(
    club_id: str, division_id: str, data: schemas.UpdateDivision, user: None
):
    """Fetches the division info list from db

    Args:
        club_id: Object id for club
        division_id (str):  Object id of in division
        data: Update data for
        user: User details of the logged in user
    Returns:
        Dict: Info of division in the form of a dict
    """

    try:
        division_info = await get_division_info_from_db(division_id)
        if not division_info:
            return None

        season_id = division_info.get("seasonId")
        season_data = mongodb_client[DBInfo.database][CollInfo.season].find_one(
            {"_id": ObjectId(season_id)}
        )
        league_id = division_info.get("leagueId")
        league_info = await internal.get_league_full_info_from_db(league_id)
        league_name = league_info.get("name")
        if await internal.check_round_schedule_match_exist(division_id):
            data.bookedCourtsTimes = None

        level = data.level if data.level else division_info.get("level")
        sub_level = data.level if data.subLevel else division_info.get("subLevel")
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    if data.bookedCourtsTimes:
                        await internal.remove_bookings_for_series_division(
                            division_id, session
                        )
                        for book_court_time in data.bookedCourtsTimes:
                            book_court = await create_booking_for_league(
                                book_court_time=book_court_time,
                                season_start_date=season_data.get("startDate")
                                if season_data
                                else "",
                                season_end_date=season_data.get("endDate")
                                if season_data
                                else "",
                                category="series game ordinary",
                                level=level,
                                sub_level=sub_level,
                                club_id=club_id,
                                division_id=division_id,
                                session=session,
                                league_name=league_name,
                                division_name=division_info.get("name"),
                                user=user,
                            )
                            if not book_court:
                                raise ValueError("Overlap time with court booking")

                    # Update data in division
                    return mongodb_client[DBInfo.database][
                        CollInfo.division
                    ].find_one_and_update(
                        {"_id": ObjectId(division_id)},
                        {"$set": data.dict(exclude_none=True)},
                        return_document=ReturnDocument.AFTER,
                        session=session,
                    )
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


async def remove_point_table_info_from_divisions(
    division_ids: List[str], session: Optional[ClientSession] = None
):
    """
    Remove the point table info from the divisions in the database.

    Args:
        :param division_ids: List of division IDs to update point table info.
        :param session: Optional session for the database transaction.
        :return: None
    """
    try:
        mongodb_client[DBInfo.database][CollInfo.division].update_many(
            {"_id": {"$in": [ObjectId(division_id) for division_id in division_ids]}},
            {"$set": {"pointsTable": []}},
            session=session,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def update_paid_status_of_the_team_in_division_from_db(
    division_id: str, team_id: str, paid_status: PAYMENT_STATUS_TYPE
):
    """
    Update the paid status of a team within a specific division in the database.

    Args:
        division_id (str): The unique identifier of the division in the database.
        team_id (str): The unique identifier of the team whose paid status needs to be updated.
        paid_status (str): The new paid status of the team.

    Returns:
        bool: The updated paid status of the team after the database update.

    Raises:
        Exception: If there is an error while updating the database, this function raises an exception.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.division].find_one_and_update(
            {"_id": ObjectId(division_id), "removed": {"$ne": True}},
            {"$set": {"teams.$[elem].status": paid_status}},
            array_filters=[{"elem.teamId": team_id}],
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def add_team_to_division(division_id: str, division_data: dict, team_id: str):
    """add team to the team list of division

    Args:
        division_id (str):  Object id of in division
        division_data (dict): division data current division.
        team_id (str): team id to add to the division
    Returns:
        Dict: Info of division in the form of a dict
    """
    season_id = division_data.get("seasonId", "")
    season_info = await internal.get_season_info_from_db(season_id)
    team_info = await internal.get_team_info_from_db(team_id)
    teams_per_division = season_info.get("teamsPerDivision")
    teams = division_data.get("teams")
    if teams and len(teams) >= teams_per_division:
        utils.raise_exception(
            message=f"total teams in the division can not be larger than {teams_per_division}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    season_id = division_data.get("seasonId")
    division_for_team = mongodb_client[DBInfo.database][CollInfo.division].find_one(
        {"seasonId": season_id, "teams": {"$elemMatch": {"teamId": team_id}}}
    )
    if division_for_team:
        utils.raise_exception(
            message=f"team already exist in another division: {division_for_team.get('_id')}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    team = schemas.DivisionTeam(teamId=str(team_id), teamName=team_info.get("name"))

    try:
        if teams is None:
            mongodb_client[DBInfo.database][CollInfo.division].update_one(
                {"_id": ObjectId(division_id)}, {"$set": {"teams": [team.dict()]}}
            )
        mongodb_client[DBInfo.database][CollInfo.division].update_one(
            {"_id": ObjectId(division_id)}, {"$push": {"teams": team.dict()}}
        )
    except Exception as e:
        utils.raise_exception(
            message=f"team {team_id} can not be add to division {division_id}: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


async def update_team_name_in_divisions(
    team_id: str, team_name: str, session: Optional[ClientSession] = None
):
    try:
        # update team name in teams list
        mongodb_client[DBInfo.database][CollInfo.division].update_many(
            {
                "teams": {"$elemMatch": {"teamId": team_id}},
                "removed": {"$ne": True},
            },
            {
                "$set": {
                    "teams.$[elem].teamName": team_name,
                    "pointsTable.$[elem].teamName": team_name,
                }
            },
            array_filters=[{"elem.teamId": team_id}],
            session=session,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def delete_team_from_division(division_id: str, team_id: str):
    """delete team from the division

    Args:
        division_id (str):  Object id of in division
        team_id (str): team id to add to the division
    Returns:
        Dict: Info of division in the form of a dict
    """
    try:
        result = mongodb_client[DBInfo.database][CollInfo.division].update_one(
            {"_id": ObjectId(division_id)}, {"$pull": {"teams": {"teamId": team_id}}}
        )
    except Exception:
        utils.raise_exception(
            message=f"team {team_id} can not be deleted from division {division_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    if result.modified_count > 0:
        return {"message": "Team deleted successfully to the division"}
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "message": f"Team {team_id} not found in exist in division {division_id}"
            },
        )


async def check_season_duration_for_round_schedule_matches(
    division_id: str, division_data: dict, season_data: dict
):
    """
    Check if season have enough time to finish the division's round matches.

    Args:
        division_id (str): unique id of the division
        division_data (dict): division data of the division_id
        season_data (dict): season data of that division
    Returns:
        Dict: Info of division in the form of a dict
    """
    start_date = season_data.get("startDate", "")
    end_date = season_data.get("endDate", "")
    season_start = datetime.strptime(start_date, "%Y-%m-%d")
    season_end = datetime.strptime(end_date, "%Y-%m-%d")
    difference = season_end - season_start + timedelta(days=1)
    season_duration = difference.days
    teams = division_data.get("teams", [])
    total_team = len(teams)
    match_type = season_data.get("matchType")
    total_leg = 2 if match_type == "Double" else 1
    match_per_week = season_data.get("matchesPerTeamPerWeek", 0)
    total_week_single_match = total_team if total_team % 2 == 1 else total_team - 1
    total_week_need = math.ceil((total_week_single_match * total_leg) / match_per_week)
    if season_duration < total_week_need * 7:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Duration is not enough for play round schedule matches"
            },
        )
    booking_slot_needed_per_week = (total_team // 2) * match_per_week
    total_available_slot_per_week = await get_total_slot_per_week_info_from_db(
        division_id
    )
    if booking_slot_needed_per_week > total_available_slot_per_week:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"Booking slot per week must be equal to {booking_slot_needed_per_week} for division: {division_id}"
                f"current booking  slot per week = {total_available_slot_per_week}"
            },
        )
    return True


async def get_total_slot_per_week_info_from_db(division_id: str):
    """Fetches the division info list from db

    Args:
        division_id (str):  Object id of in division

    Returns:
        int: get total slot per week for a division
    """

    try:
        division_info = mongodb_client[DBInfo.database][CollInfo.division].find_one(
            {"_id": ObjectId(division_id), "draft": False}
        )
        if not division_info:
            return 0

        book_court_times = division_info.get("bookedCourtsTimes")
        total_slots = 0

        for book_court_time in book_court_times:
            weekdays = book_court_time.get("weekday")
            weekday_slots = book_court_time.get("weekdaySlots")

            if weekdays:
                total_slots += len(weekdays) * len(weekday_slots)

        return total_slots

    except Exception as e:
        utils.raise_exception(e=e)


async def generate_round_db(
    schedule,
    club_activity_records,
    division_id,
    team_info_dict,
    player_list_dict,
    league_data,
    team_info_list,
    total_team_temp,
    total_leg,
    unassigned_booking_slot_per_week,
):
    try:
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    for k, round_matches in enumerate(schedule):
                        for match in round_matches:
                            if club_activity_records:
                                activity_record = club_activity_records.pop(0)
                                court_id = activity_record.get("court_ids")[0]
                                court_info = await internal.get_court_info(court_id)
                                court_name = court_info.get("name")
                                series_match = schemas.SeriesMatch(
                                    divisionId=division_id,
                                    scheduleRound=k + 1,
                                    bookingId=str(activity_record.get("_id")),
                                    startDatetime=activity_record.get("start_datetime"),
                                    endDatetime=activity_record.get("end_datetime"),
                                    courtId=activity_record.get("court_ids")[0],
                                    courtName=court_name,
                                )
                            else:
                                series_match = schemas.SeriesMatch(
                                    divisionId=division_id,
                                    scheduleRound=k + 1,
                                    bookingId=None,
                                    startDatetime=None,
                                    endDatetime=None,
                                    courtId=None,
                                    courtName=None,
                                )

                            series_match_teams: List[Any] = list()
                            match_player_info_list = list()
                            for team_id in match:
                                team_info = team_info_dict.get(team_id, {})
                                match_team = schemas.RoundScheduleTeam(
                                    teamId=team_id, teamName=team_info.get("name")
                                )
                                player_list: List[Any] = list()
                                for player in team_info.get("players"):
                                    player_info = schemas.RoundScheduleTeamPlayer(
                                        playerId=player.get("playerId"),
                                        name=player.get("name"),
                                        profilePic=player.get("profilePic"),
                                        profilePicThumb=player.get("profilePicThumb"),
                                        isAdmin=player.get("isAdmin"),
                                    )
                                    match_player_info_list.append(
                                        player_list_dict[player.get("playerId")]
                                    )
                                    player_list.append(player_info.dict())
                                match_team.players = player_list
                                series_match_teams.append(match_team.dict())
                            series_match.teams = series_match_teams
                            match_info = await internal.create_series_match_db(
                                series_match, session
                            )
                            match_id = str(match_info.inserted_id)
                            await internal.create_chat_channel_for_series_match(
                                match_id, match_player_info_list, league_data
                            )
                        if unassigned_booking_slot_per_week > 0:
                            for _ in range(unassigned_booking_slot_per_week):
                                if club_activity_records:
                                    club_activity_records.pop(0)
                    point_tables = []
                    position_index = 1
                    for team in team_info_list:
                        point_table = schemas.DivisionPointTable(
                            teamId=str(team.get("_id")),
                            teamName=team.get("name"),
                            currentPosition=position_index,
                            totalMatches=(total_team_temp - 1) * total_leg,
                        )
                        point_tables.append(point_table.dict())
                        position_index = position_index + 1
                    division_info = mongodb_client[DBInfo.database][
                        CollInfo.division
                    ].find_one_and_update(
                        {"_id": ObjectId(division_id)},
                        {"$set": {"pointsTable": point_tables}},
                        return_document=ReturnDocument.AFTER,
                        session=session,
                    )
                    await add_equipment_provided_by_team_in_match(
                        division_info, (total_team_temp - 1) * total_leg, session
                    )
                except Exception as e:
                    session.abort_transaction()
                    utils.raise_exception(e=e)
        return {
            "message": f"Rounds successfully generated for division with ID: {division_id}"
        }
    except Exception as e:
        utils.raise_exception(
            message=f"round schedule matches can not be created: server error: {e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


async def generate_round_schedule_matches_for_division(
    division_data: dict,
    match_type: str,
    league_data: dict,
    booking_slot_needed_per_week: str,
):
    """
    Generate  rounds  and matches for a division with a total of n participating teams.
    Args:
        division_data (dict): division information for a division
        match_type: match type (Single/Double) for round schedule
        league_data: league information of the requested league id
        booking_slot_needed_per_week: booking slot needed per week
    Returns:
        bool: return true if success otherwise false
    """
    division_id = str(division_data.get("_id"))
    teams = division_data.get("teams", {})
    team_ids = [team.get("teamId") for team in teams]
    team_info_list = await internal.get_team_list_by_id(team_ids=team_ids)
    player_list_dict = await internal.get_all_player_list_info_for_division_teams(
        team_info_list
    )
    league_type = league_data.get("leagueType", "NORMAL")
    if len(teams) != len(team_info_list):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "All teams are not found in league teams"},
        )

    total_team = len(team_ids)
    total_team_temp = total_team
    total_team_ids = total_team
    # Check total team number is odd. If Odd teams add a mock team to the list
    if total_team % 2 != 0:
        team_ids.append("mock")
        total_team += 1

    total_round = total_team - 1
    schedule = list()

    for _ in range(total_round):
        matches = []
        for i in range(total_team // 2):
            match = (team_ids[i], team_ids[-i - 1])
            if "mock" not in match:
                matches.append(match)
        schedule.append(matches)
        # Rotate the teams for the next round
        team_ids.insert(1, team_ids.pop())

    team_info_dict = {
        str(team_info.get("_id")): team_info for team_info in team_info_list
    }

    total_leg = 1
    if match_type == "Double":
        total_leg = 2
        schedule.extend(schedule)

    booking_required = True if league_type == "NORMAL" else False
    club_activity_records = []
    unassigned_booking_slot_per_week = 0

    if booking_required:
        try:
            club_activity_records = (
                await internal.get_all_activity_records_for_division(division_id)
            )
        except Exception as e:
            utils.raise_exception(
                message=f"round schedule matches can not be created: server error: {e}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        if len(club_activity_records) < total_round * (total_team_ids // 2) * total_leg:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"message": "Booking is not enough for round schedule matches"},
            )

        booking_slot_needed_per_week_division = total_team_temp // 2
        unassigned_booking_slot_per_week = int(booking_slot_needed_per_week) - int(
            booking_slot_needed_per_week_division
        )

    await generate_round_db(
        schedule=schedule,
        club_activity_records=club_activity_records,
        division_id=division_id,
        team_info_dict=team_info_dict,
        player_list_dict=player_list_dict,
        league_data=league_data,
        team_info_list=team_info_list,
        total_team_temp=total_team_temp,
        total_leg=total_leg,
        unassigned_booking_slot_per_week=unassigned_booking_slot_per_week,
    )

    if booking_required:
        await delete_unassigned_match_booking_series(division_id)


async def send_notification_to_division_team(division_info: dict):
    """
    Send notification to the team admin for all unpaid team in a  division
    Args:
        division_info (dict):  division data
    Returns:
        dict: return successful message if notification sent successfully
    """
    division_id = str(division_info.get("_id"))
    teams = division_info.get("teams", {})
    unpaid_teams = [
        team.get("teamId") for team in teams if team.get("status") != "PAID"
    ]
    if not unpaid_teams:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "All teams have paid. Will not send a notification."},
        )
    unpaid_team_info = await internal.get_team_list_by_id(unpaid_teams)
    admin_ids = [ObjectId(team.get("adminId")) for team in unpaid_team_info]
    result = await send_payment_notification_for_series_game(
        admin_ids, division_id, division_info
    )
    if result:
        return {
            "message": f"Payment notification has been sent to all teams that have not paid in division {division_id}"
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Payment notification sent failed"},
        )


async def send_notification_to_division_single_team(division_info: dict, team_id: str):
    """
    Send notification to the team admin for all unpaid team in a  division
    Args:
        division_info (dict):  division data
        team_id (str): unique identifier of team
    Returns:
        dict: return successful message if notification sent successfully
    """
    division_id = str(division_info.get("_id"))
    teams = division_info.get("teams", {})
    selected_teams = [team for team in teams if team.get("teamId") == team_id]
    if not selected_teams:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"No team exist in  with team id: {team_id} in division: {division_id}"
            },
        )
    selected_team = selected_teams[0]
    if selected_team.get("status") == "PAID":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": f"Team {team_id} has already paid."},
        )
    team_info = await internal.get_team_info_from_db(team_id)
    admin_id = ObjectId(team_info.get("adminId"))
    result = await send_payment_notification_for_series_game(
        [admin_id], division_id, division_info
    )
    if result:
        return {
            "message": f"Payment notification has been sent to team {team_id} in division {division_id}"
        }
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Payment notification sent failed"},
        )


async def get_payment_for_division_single_team(division_info: dict, team_id: str):
    """
    Get payment for a single team in a division
    Args:
        division_info (dict):  division data
        team_id (str): unique identifier of team
    Returns:
        dict: return successful message if notification sent successfully
    """
    division_id = str(division_info.get("_id"))
    teams = division_info.get("teams", {})
    selected_teams = [team for team in teams if team.get("teamId") == team_id]
    if not selected_teams:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"No team exist in  with team id: {team_id} in division: {division_id}"
            },
        )
    selected_team = selected_teams[0]
    if selected_team.get("status") == "PAID":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": f"Team {team_id} has already paid."},
        )
    team_info = await internal.get_team_info_from_db(team_id)
    admin_id = ObjectId(team_info.get("adminId"))
    league_info = await internal.get_league_full_info_from_db(
        division_info.get("leagueId")
    )
    clubId = league_info.get("clubId")
    club_info = await internal.get_club_info_from_db(clubId)
    season_info = await internal.get_season_info_from_db(
        division_info.get("seasonId", "")
    )
    player_infos = await database.get_players_info_for_notification_by_mongodb_ids(
        player_ids=[admin_id]
    )
    if not player_infos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "Could not find player infos for admin"},
        )
    player_info = player_infos[0]

    try:
        timezone_name = await internal.get_club_timezone(league_info.get("clubId"))
        if not timezone_name:
            timezone_name = "UTC"
        season_start_date_milliseconds = await internal.get_season_start_datetime_utc(
            season_info.get("startDate"), timezone_name
        )
        season_end_date_milliseconds = await internal.get_season_end_datetime_utc(
            season_info.get("endDate"), timezone_name
        )
        currency = club_info.get("currency")
        cancellation_fee = CANCELLATION_FEE.get(currency, 0)
        player_info_payload = await create_notification_payload_for_payment_series_game(
            player_info["name"],
            division_id,
            division_info,
            season_info,
            league_info,
            clubId,
            club_info,
            timezone_name,
            cancellation_fee,
            season_start_date_milliseconds,
            season_end_date_milliseconds,
        )
        player_info.update(player_info_payload)
        return player_info

    except Exception as e:
        utils.raise_exception(e=e)


async def delete_divisions_of_league(league_id: str):
    try:
        mongodb_client[DBInfo.database][CollInfo.division].delete_many(
            {"leagueId": league_id, "draft": True}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def add_equipment_provided_by_team_in_match(
    division_info: dict, total_matches_per_team: int, session=None
):
    """
    set equipment provided by team in series match
    Args:
        division_info (dict):  division data
        total_matches_per_team (int): total matches for the division
        session: pymongo.client_session.ClientSession.
    Returns:
        dict: return successful message if team added successfully
    """
    try:
        division_id = str(division_info.get("_id"))
        teams = division_info.get("teams", {})
        equipment_provided_count = dict()
        equipment_not_provided_count = dict()
        matches_equipment_team_dict = dict()
        per_team_equipment_matches = total_matches_per_team // 2
        per_team_not_equipment_matches = (
            total_matches_per_team - per_team_equipment_matches
        )
        logger.info(
            "per team", per_team_equipment_matches, per_team_not_equipment_matches
        )
        for team in teams:
            equipment_provided_count[team.get("teamId")] = 0
            equipment_not_provided_count[team.get("teamId")] = 0
        series_matches = await internal.get_all_series_match_for_division(
            division_id, session
        )
        for series_match in series_matches:
            match_teams = series_match.get("teams")
            match_id = series_match.get("_id")
            team_id1 = match_teams[0].get("teamId")
            team_id2 = match_teams[1].get("teamId")
            random_number = random.choice([0, 1])
            if random_number == 0:
                select_team = team_id1
                not_selected_team = team_id2
            else:
                select_team = team_id2
                not_selected_team = team_id1
            equipment_provided_team = None
            if equipment_provided_count[select_team] < per_team_equipment_matches:
                if (
                    equipment_not_provided_count[not_selected_team]
                    < per_team_not_equipment_matches
                ):
                    matches_equipment_team_dict[match_id] = select_team
                    equipment_provided_count[select_team] += 1
                    equipment_not_provided_count[not_selected_team] += 1
                    equipment_provided_team = select_team
                else:
                    matches_equipment_team_dict[match_id] = not_selected_team
                    equipment_provided_count[not_selected_team] += 1
                    equipment_not_provided_count[select_team] += 1
                    equipment_provided_team = not_selected_team
            else:
                select_team = team_id1 if random_number == 1 else team_id2
                matches_equipment_team_dict[match_id] = select_team
                equipment_provided_count[select_team] += 1
                equipment_not_provided_count[not_selected_team] += 1
                equipment_provided_team = select_team

            update_date = {"equipmentProviderTeam": equipment_provided_team}
            _ = await internal.update_match_info(match_id, update_date, session)
    except Exception as e:
        utils.raise_exception(e=e)


async def create_notification_payload_for_payment_series_game(
    player_name,
    division_id,
    division_info,
    season_info,
    league_info,
    clubId,
    club_info,
    timezone_name,
    cancellation_fee,
    start_time,
    end_time,
):
    player_info = dict()
    player_info["title"] = player_name
    player_info[
        "body"
    ] = f"You have been assigned to a division: {division_info.get('name')}. Pay now to keep your place."
    player_info["imageUrl"] = league_info["profilePic"]

    player_info["payload"] = {
        "type": "series",
        "clubId": clubId,
        "clubName": club_info.get("name", ""),
        "clubTimeZone": timezone_name if timezone_name else "",
        "country": club_info.get("country", ""),
        "currency": club_info.get("currency", ""),
        "cancellationFee": str(cancellation_fee),
        "amount": str(division_info.get("pricePerTeam", "")),
        "leagueId": division_info.get("leagueId", ""),
        "leagueName": league_info.get("name", ""),
        "divisionId": division_id,
        "divisionName": division_info.get("name", ""),
        "seasonId": division_info.get("seasonId", ""),
        "payFor": "series",
        "gameType": "padel",
        "timestampStartDatetimeUTC": str(start_time),
        "timestampEndDatetimeUTC": str(end_time),
        "matchType": season_info.get("matchType", ""),
        "imageUrl": league_info.get("profilePic", ""),
    }
    return player_info


async def create_notification_payload_for_add_team_series_game(
    player_name,
    division_id,
    division_info,
    season_info,
    league_info,
    clubId,
    club_info,
    timezone_name,
    start_time,
    end_time,
):
    league_name = league_info.get("name")
    player_info = dict()
    player_info["title"] = player_name
    player_info[
        "body"
    ] = f"Your team has been added to a division: {division_info.get('name')} of league: {league_name}."
    player_info["imageUrl"] = league_info["profilePic"]

    player_info["payload"] = {
        "type": "series add team",
        "clubId": clubId,
        "clubName": club_info.get("name", ""),
        "clubTimeZone": timezone_name if timezone_name else "",
        "country": club_info.get("country", ""),
        "leagueId": division_info.get("leagueId", ""),
        "leagueName": league_info.get("name", ""),
        "divisionId": division_id,
        "divisionName": division_info.get("name", ""),
        "seasonId": division_info.get("seasonId", ""),
        "gameType": "padel",
        "timestampStartDatetimeUTC": str(start_time),
        "timestampEndDatetimeUTC": str(end_time),
        "matchType": season_info.get("matchType", ""),
        "imageUrl": league_info.get("profilePic", ""),
    }
    return player_info


async def send_payment_notification_for_series_game(
    admin_ids, division_id, division_info
):
    league_info = await internal.get_league_full_info_from_db(
        division_info.get("leagueId")
    )
    clubId = league_info.get("clubId")
    club_info = await internal.get_club_info_from_db(clubId)
    currency = club_info.get("currency")
    cancellation_fee = CANCELLATION_FEE.get(currency, 0)
    season_info = await internal.get_season_info_from_db(
        division_info.get("seasonId", "")
    )
    player_infos = await database.get_players_info_for_notification_by_mongodb_ids(
        player_ids=admin_ids
    )
    if not player_infos:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": "Could not find player infos for admin"},
        )
    try:
        timezone_name = await internal.get_club_timezone(league_info.get("clubId"))
        if not timezone_name:
            timezone_name = "UTC"
        season_start_date_milliseconds = await internal.get_season_start_datetime_utc(
            season_info.get("startDate"), timezone_name
        )
        season_end_date_milliseconds = await internal.get_season_end_datetime_utc(
            season_info.get("endDate"), timezone_name
        )
        # Send notification to all players
        for player_info in player_infos:
            # title with club name and date time with club_info timezone
            player_info_payload = (
                await create_notification_payload_for_payment_series_game(
                    player_info["name"],
                    division_id,
                    division_info,
                    season_info,
                    league_info,
                    clubId,
                    club_info,
                    timezone_name,
                    cancellation_fee,
                    season_start_date_milliseconds,
                    season_end_date_milliseconds,
                )
            )
            player_info.update(player_info_payload)
        await database.create_send_same_notifications_to_players_series_game(
            notifications_list=player_infos
        )
        email_list = [player["email"] for player in player_infos]
        await create_and_send_payment_email_to_team_admin(
            email_list,
            club_info.get("name"),
            division_info.get("name"),
            league_info.get("name"),
            division_info.get("leagueId"),
            club_info.get("country", ""),
        )
        return True

    except Exception as e:
        utils.raise_exception(e=e)


async def create_and_send_payment_email_to_team_admin(
    email_list, club_name, division_name, league_name, league_id, country
):
    link = f"https://padelmates.co/app/#/app/league/{league_id}"
    sender_email = config_loader.send_grid_config.get("no_reply_email")
    body = """
        <head>
            <title>Email Template</title>
            <style>
                 body {{
                    font - family: Arial, 'Helvetica Neue', Helvetica, sans-serif;
                   line-height: 1.5;
                   color: #333333;
                 }}
                 .email-container {{
                    max - width: 600px;
                   margin: 0 auto;
                 }}
                 .email-content {{
                    padding: 20px;
                   background-color: #ffffff;
                 }}
                 .button {{
                    display: inline-block;
                   padding: 10px 20px;
                   margin: 10px 0;
                   background-color: #007bff;
                   color: #ffffff;
                   text-decoration: none;
                   border-radius: 5px;
                   font-weight: bold;
                 }}
            </style>
        </head>
    """
    if country and country.lower() == "sweden":
        body = (
            body
            + f"""
        <body>
            <div class="email-container">
            <div class="email-content">
            <p><strong>Hallå där!</strong></p>
            <p>Du har blivit tilldelad en divisionen: {division_name} i ligan: {league_name}.</p>
            <p>För att bekräfta din plats, vänligen öppna Padel Mates-appen och hitta ligan eller avisering om betalning:</p>
            <a href={link} class="button">Bekräfta din plats</a>
            <p><strong>Tack!</strong></p>
            </div>
            </div>
        </body>
        """
        )
        subject = f"Padel Mates Series Games: Bekräfta din plats på {league_name})"
    else:
        body = (
            body
            + f"""
        <body>
            <div class="email-container">
            <div class="email-content">
            <p><strong>Hi there!</strong></p>
            <p>You have been assigned to a division: {division_name} of League: {league_name}.</p>
            <p>To confirm your place, please open the Padel Mates app and find the league or notification for payment:</p>
            <a href={link} class="button">Confirm Your Place</a>
            <p><strong>Thanks!</strong></p>
            </div>
            </div>
        </body>
        """
        )
        subject = f"Padel Mates Series Games: Confirm your place at {league_name})"

    message = Mail(
        subject=subject,
        html_content=body,
    )
    message.from_email = From(email=sender_email, name=club_name)
    message.to = [To(email=sender_email, name=club_name)]
    message.bcc = [Bcc(email) for email in email_list]
    sg = SendGridAPIClient(config_loader.send_grid_config.get("api_key"))
    return sg.send(message)


async def delete_unassigned_match_booking_series(division_id: str):
    activity_records = await database.get_activity_records_for_series_division(
        division_id
    )
    activity_records_ids = [
        activity_record["_id"] for activity_record in activity_records
    ]
    series_matches = await internal.get_all_series_match_for_division(division_id)
    series_match_booking_ids = [match["bookingId"] for match in series_matches]
    unassigned_activity_ids = list(
        set(activity_records_ids) - set(series_match_booking_ids)
    )
    activity_object_ids = []
    club_booking_Object_ids = []

    for activity_record in activity_records:
        if activity_record["_id"] in unassigned_activity_ids:
            activity_object_ids.append(ObjectId(activity_record["_id"]))
            club_booking_Object_ids.append(ObjectId(activity_record["activity_id"]))

    await database.remove_activity_records(activity_object_ids)
    await database.remove_club_booking(club_booking_Object_ids)


async def remove_league_divisions_from_db(
    league_id: str, session: Optional[ClientSession] = None
):
    """
    Removes the divisions from the database that contains the league_id.

    Args:
        league_id (str): The unique identifier of the league.
        session (ClientSession): The session to use for the database transaction.

    Returns:
        dict or None: A dictionary containing the updated divisions information after removal, or None if no divisions
        were not found.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.division].update_many(
            {"leagueId": league_id},
            {"$set": {"removed": True}},
            session=session,
        )

    except Exception as e:
        utils.raise_exception(e=e)
