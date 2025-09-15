from datetime import datetime, timedelta
from datetime import timezone as datetime_timezone
from typing import Optional, Union

import pytz
from bson import ObjectId
from fastapi import HTTPException, status
from pymongo import ReturnDocument
from pymongo.client_session import ClientSession

import database
import external_endpoint
import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def get_season_end_date(season_start_date, total_week_rounds):
    formatted_start_date = datetime.strptime(season_start_date, "%Y-%m-%d")

    season_end_date = formatted_start_date + timedelta(days=(7 * total_week_rounds - 1))
    season_end_date_str = season_end_date.strftime("%Y-%m-%d")
    return season_end_date_str


async def create_season_db(
    season_data: Union[
        schemas.LeagueSeason, schemas.CreateSeason, schemas.DraftLeagueSeason
    ],
    session=None,
):
    try:
        return mongodb_client[DBInfo.database][CollInfo.season].insert_one(
            season_data.dict(), session=session
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_season_list_full_info_from_db(league_id: str):
    """Fetches the League info from db

    Args:
        league_id (str):  Unique id of the league

    Returns:
        List: List of season info of league in the form of a dict
    """

    try:
        season_list = list(
            mongodb_client[DBInfo.database][CollInfo.season].find(
                {"leagueId": league_id, "removed": {"$ne": True}}
            )
        )
        for season in season_list:
            season["_id"] = str(season.get("_id"))
        return season_list
    except Exception as e:
        utils.raise_exception(e=e)


async def get_latest_season_of_league(league_id: str):
    """Get Last season of a league

    Args:
        league_id (str):  Unique id of the league

    Returns:
        Dict: Last Season Info
    """

    try:
        result = list(
            mongodb_client[DBInfo.database][CollInfo.season]
            .find({"leagueId": league_id, "removed": {"$ne": True}, "draft": False})
            .sort("endDate", -1)
            .limit(1)
        )
        if result:
            return result[0]
        return None
    except Exception as e:
        utils.raise_exception(e=e)


async def check_season_status(season_start: str, season_end: str):
    try:
        date_format = "%Y-%m-%d"
        start_date = datetime.strptime(season_start, date_format)
        end_date = datetime.strptime(season_end, date_format)
        current_date = datetime.now()

        if end_date < current_date:
            return "Finished"
        elif start_date > current_date:
            return "Upcoming"
        else:
            return "Playing"
    except ValueError:
        raise ValueError("Date format is invalid")


async def get_first_season_of_league(league_id: str):
    """Get first season of a league

    Args:
        league_id (str):  Unique id of the league

    Returns:
        Dict: Get first Season Info
    """

    try:
        result = list(
            mongodb_client[DBInfo.database][CollInfo.season]
            .find({"leagueId": league_id, "removed": {"$ne": True}, "draft": False})
            .sort("startDate", 1)
            .limit(1)
        )
        if result:
            return str(result[0].get("_id"))
        return None
    except Exception as e:
        utils.raise_exception(e=e)


async def get_season_info_from_db(season_id: str):
    """Fetches the season info list from db

    Args:
        season_id (str):  Object id of in season

    Returns:
        Dict: Info of season in the form of a dict
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.season].find_one(
            {"_id": ObjectId(season_id), "draft": False, "removed": {"$ne": True}}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_season_start_datetime_utc(start_date: str, timezone_name="UTC"):
    """
    get the season end datetime with 23 hours 59 minutes and 59 seconds

    Args:
        start_date (str):  season end_date
        timezone_name (str): timezone
    Returns:
        datetime: return utc datetime of season end
    """
    formatted_start_date = datetime.strptime(start_date, "%Y-%m-%d")

    timezone = pytz.timezone(timezone_name)

    # Localize the input datetime to the specified timezone
    input_datetime = timezone.localize(formatted_start_date)

    # Convert the future datetime to UTC time
    season_start_date_utc = input_datetime.astimezone(pytz.UTC)

    season_start_milliseconds = int(
        season_start_date_utc.replace(tzinfo=datetime_timezone.utc).timestamp() * 1000
    )
    return season_start_milliseconds


async def get_season_end_datetime_utc(end_date: str, timezone_name="UTC"):
    """
    get the season end datetime with 23 hours 59 minutes and 59 seconds

    Args:
        end_date (str):  season end_date
        timezone_name (str): timezone
    Returns:
        datetime: return utc datetime of season end
    """
    formatted_end_date = datetime.strptime(end_date, "%Y-%m-%d")

    timezone = pytz.timezone(timezone_name)

    # Localize the input datetime to the specified timezone
    input_datetime = timezone.localize(formatted_end_date)

    # Calculate the date and time 23 hours, 59 minutes, and 59 seconds later
    future_datetime = input_datetime + timedelta(hours=23, minutes=59, seconds=59)

    # Convert the future datetime to UTC time
    season_end_date_utc = future_datetime.astimezone(pytz.UTC)

    season_end_milliseconds = int(
        season_end_date_utc.replace(tzinfo=datetime_timezone.utc).timestamp() * 1000
    )

    return season_end_milliseconds


def update_teams(current_division_data, removed_team_id_list, add_team_list):
    current_division_team_list = current_division_data.get("teams", [])
    current_division_data["teams"] = [
        schemas.DivisionTeam(
            teamId=team.get("teamId"), teamName=team.get("teamName")
        ).dict()
        for team in current_division_team_list
        if team.get("teamId") not in removed_team_id_list
    ]
    for team in add_team_list:
        current_division_data["teams"].append(
            schemas.DivisionTeam(
                teamId=team.get("teamId"), teamName=team.get("teamName")
            ).dict()
        )


async def move_team_straight(
    division_list,
    division_copy,
    relegated_team_count,
    total_division,
    promoted_team_count,
):
    for i in range(len(division_list)):
        current_division = division_list[i]
        points_table = division_copy[i].get("pointsTable")
        if i == 0:
            removed_teams = points_table[-relegated_team_count:]
        elif i >= total_division - 1:
            removed_teams = points_table[:promoted_team_count]
        else:
            removed_teams = (
                points_table[:promoted_team_count]
                + points_table[-relegated_team_count:]
            )
        removed_team_ids = [remove_team["teamId"] for remove_team in removed_teams]
        add_teams = []
        if i >= 1:
            prev_division = division_copy[i - 1]
            relegated_teams = prev_division["pointsTable"][-relegated_team_count:]
            for team in relegated_teams:
                add_teams.append(team)
        if i < len(division_list) - 1:
            next_division = division_copy[i + 1]
            promoted_teams = next_division["pointsTable"][:promoted_team_count]
            for team in promoted_teams:
                add_teams.append(team)
        update_teams(current_division, removed_team_ids, add_teams)


async def process_removed_teams(
    i, points_table, relegated_team_count, promoted_team_count, total_division
):
    if i == 0:
        removed_teams = points_table[-relegated_team_count:]
    elif i == 1:
        divided_promoted_teams_count = promoted_team_count - (promoted_team_count // 2)
        if total_division == 2:
            removed_teams = points_table[:promoted_team_count]
        elif total_division == 3:
            removed_teams = points_table[:divided_promoted_teams_count]
        else:
            removed_teams = (
                points_table[:divided_promoted_teams_count]
                + points_table[-relegated_team_count:]
            )
    elif i == 2:
        divided_promoted_teams_count = promoted_team_count // 2
        if total_division <= 3:
            removed_teams = points_table[:divided_promoted_teams_count]
        else:
            removed_teams = (
                points_table[:divided_promoted_teams_count]
                + points_table[-relegated_team_count:]
            )
    elif i >= total_division - 2:
        removed_teams = points_table[:promoted_team_count]
    else:
        removed_teams = (
            points_table[:promoted_team_count] + points_table[-relegated_team_count:]
        )
    return removed_teams


async def move_team_tree_style(
    division_list,
    division_copy,
    relegated_team_count,
    total_division,
    promoted_team_count,
):
    for i in range(total_division):
        current_division = division_list[i]
        points_table = division_copy[i].get("pointsTable")

        removed_teams = process_removed_teams(
            i=i,
            points_table=points_table,
            relegated_team_count=relegated_team_count,
            promoted_team_count=promoted_team_count,
            total_division=total_division,
        )

        removed_team_ids = [remove_team["teamId"] for remove_team in removed_teams]
        add_teams = []
        if i == 0:
            if total_division == 2:
                next_division = division_copy[1]
                promoted_teams = next_division["pointsTable"][:promoted_team_count]
                for team in promoted_teams:
                    add_teams.append(team)
            else:
                divided_promoted_teams_count = promoted_team_count // 2
                next_division_1 = division_copy[1]
                next_division_2 = division_copy[2]
                promoted_teams_2 = next_division_2["pointsTable"][
                    :divided_promoted_teams_count
                ]
                second_promoted_team = (
                    promoted_team_count - divided_promoted_teams_count
                )
                promoted_teams_1 = next_division_1["pointsTable"][:second_promoted_team]
                for team in promoted_teams_1:
                    add_teams.append(team)
                for team in promoted_teams_2:
                    add_teams.append(team)
            update_teams(current_division, removed_team_ids, add_teams)
            continue
        elif i == 1:
            prev_division = division_copy[0]
            relegated_teams = prev_division["pointsTable"][-relegated_team_count:]
            if total_division > 2:
                divided_relegated_teams_count = relegated_team_count - (
                    relegated_team_count // 2
                )
                relegated_teams = relegated_teams[:divided_relegated_teams_count]
            for team in relegated_teams:
                add_teams.append(team)
        elif i == 2:
            prev_division = division_copy[0]
            divided_relegated_teams_count = relegated_team_count // 2
            if divided_relegated_teams_count != 0:
                relegated_teams = prev_division["pointsTable"][-relegated_team_count:]
                relegated_teams = relegated_teams[-divided_relegated_teams_count:]
                for team in relegated_teams:
                    add_teams.append(team)
        else:
            prev_division = division_copy[i - 2]
            relegated_teams = prev_division["pointsTable"][-relegated_team_count:]
            for team in relegated_teams:
                add_teams.append(team)
        if i < len(division_list) - 2:
            next_division = division_copy[i + 2]
            promoted_teams = next_division["pointsTable"][:promoted_team_count]
            for team in promoted_teams:
                add_teams.append(team)
        update_teams(current_division, removed_team_ids, add_teams)


async def move_team_in_division(
    division_list,
    previous_division_type,
    current_division_type,
    promoted_team_count,
    relegated_team_count,
):
    """
    move the teams between division based on settings and rank in previous season

    Args:
        division_list   (list):  season data for new season
        previous_division_type (str): previous season division type
        current_division_type (str): current season division type
        promoted_team_count (int): total number of promoted team from a divisions
        relegated_team_count (int): total number of relegated team from a divisions
    Returns:
        list : return list of new divisions
    """

    division_copy = division_list[:]
    total_division = len(division_list)
    if current_division_type == "Straight":
        await move_team_straight(
            division_list=division_list,
            division_copy=division_copy,
            relegated_team_count=relegated_team_count,
            total_division=total_division,
            promoted_team_count=promoted_team_count,
        )

    if current_division_type == "Tree-Style":
        await move_team_tree_style(
            division_list=division_list,
            division_copy=division_copy,
            relegated_team_count=relegated_team_count,
            total_division=total_division,
            promoted_team_count=promoted_team_count,
        )
    return division_list


async def create_new_season(
    request_body: schemas.NewSeason, club_id, league_name, user, booking=True
):
    """
    create new season

    Args:
        request_body (str):  season data for new season
        club_id (str): identifier of club
        league_name (str): name of the league
        user: User details of the logged in user
        booking: league type booking required
    """
    season_dict = request_body.dict()
    new_season_data = schemas.LeagueSeason(**season_dict)
    new_divisions = request_body.divisions
    user_details = await database.get_user_info_for_event_db(
        user_id=user[0], user_type=user[1]["user_type"]
    )
    qt_info = await external_endpoint.qt_system_check(club_id)
    qt_court_ids = []
    club_time_zone = await internal.get_club_timezone(club_id)
    if not club_time_zone:
        club_time_zone = "UTC"
    (
        season_start_milliseconds,
        season_end_milliseconds,
    ) = await get_season_start_end_milliseconds(
        request_body.startDate, request_body.endDate, club_time_zone
    )
    if qt_info:
        qt_court_ids = list(qt_info["objects"].keys())
    with mongodb_client.start_session() as session:
        with session.start_transaction():
            try:
                new_season = await create_season_db(new_season_data, session)
                season_id = str(new_season.inserted_id)
                club_bookings_list = []
                club_activity_records_list = []
                event_log_list = []
                if booking:
                    for book_court_time in request_body.bookedExtraCourtsTimes:
                        (
                            new_booking_list,
                            new_activity_record_list,
                            new_event_log_list,
                        ) = await internal.create_bulk_booking_for_league(
                            book_court_time=book_court_time,
                            season_start_date=request_body.startDate,
                            season_end_date=request_body.endDate,
                            category="series game extra",
                            club_id=club_id,
                            season_id=season_id,
                            league_name=league_name,
                            user=user,
                            user_details=user_details,
                            qt_info=qt_info,
                            qt_courts=qt_court_ids,
                        )
                        club_bookings_list.extend(new_booking_list)
                        club_activity_records_list.extend(new_activity_record_list)
                        event_log_list.extend(new_event_log_list)

                for division in new_divisions:
                    if division:
                        division_data = schemas.Division(
                            seasonId=season_id,
                            leagueId=request_body.leagueId,
                            name=division.name,
                            pricePerTeam=division.pricePerTeam,
                            level=division.level,
                            subLevel=division.subLevel,
                            bookedCourtsTimes=division.bookedCourtsTimes,
                            levelRange=division.levelRange,
                        )
                        created_division_data = await internal.create_division_db(
                            division_data, session
                        )
                        division_id = str(created_division_data.inserted_id)
                        if booking:
                            if division.bookedCourtsTimes is not None:
                                for book_court_time in division.bookedCourtsTimes:
                                    (
                                        new_booking_list,
                                        new_activity_record_list,
                                        new_event_log_list,
                                    ) = await internal.create_bulk_booking_for_league(
                                        book_court_time=book_court_time,
                                        season_start_date=request_body.startDate,
                                        season_end_date=request_body.endDate,
                                        category="series game ordinary",
                                        level=division.level,
                                        sub_level=division.subLevel,
                                        club_id=club_id,
                                        division_id=division_id,
                                        league_name=league_name,
                                        division_name=division.name,
                                        user=user,
                                        user_details=user_details,
                                        qt_info=qt_info,
                                        qt_courts=qt_court_ids,
                                    )
                                    club_bookings_list.extend(new_booking_list)
                                    club_activity_records_list.extend(
                                        new_activity_record_list
                                    )
                                    event_log_list.extend(new_event_log_list)
                if booking:
                    overlapping_booking = (
                        await internal.check_bulk_overlapping_activity(
                            club_id,
                            ["Book Court"],
                            season_start_milliseconds,
                            season_end_milliseconds,
                            club_activity_records_list,
                            club_time_zone,
                        )
                    )

                    if overlapping_booking:
                        exception_message = f"Overlap time with court booking with times {overlapping_booking}"
                        raise ValueError(exception_message)

                    await database.insert_booking_list_db(club_bookings_list, session)
                    await database.insert_activity_record_list_db(
                        club_activity_records_list, session
                    )
                    await database.create_multiple_event_logs_db(
                        event_log_list, session
                    )
                return {"_id": season_id}
            except ValueError as e:
                session.abort_transaction()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"message": f"{e}"},
                )
            except Exception as e:
                session.abort_transaction()
                utils.raise_exception(e=e)


async def create_new_sorted_division(
    new_sorted_division,
    season_id,
    request_body,
    session,
    club_id,
    league_name,
    user,
    booking=True,
):
    user_details = await database.get_user_info_for_event_db(
        user_id=user[0], user_type=user[1]["user_type"]
    )
    qt_info = await external_endpoint.qt_system_check(club_id)
    qt_court_ids = []
    if qt_info:
        qt_court_ids = list(qt_info["objects"].keys())
    club_bookings_list = []
    club_activity_records_list = []
    event_log_list = []
    for division in new_sorted_division:
        division_data = schemas.Division(
            seasonId=season_id,
            leagueId=request_body.leagueId,
            name=division.get("name", ""),
            pricePerTeam=division.get("pricePerTeam", 0),
            level=division.get("level"),
            subLevel=division.get("subLevel", None),
            bookedCourtsTimes=division.get("bookedCourtsTimes", []),
            levelRange=division.get("levelRange", []),
            teams=division.get("teams", []),
        )
        created_division_data = await internal.create_division_db(
            division_data, session
        )
        division_id = str(created_division_data.inserted_id)

        if booking:
            if division.get("bookedCourtsTimes") is not None:
                for book_court_time in division.get("bookedCourtsTimes"):
                    (
                        new_booking_list,
                        new_activity_record_list,
                        new_event_log_list,
                    ) = await internal.create_bulk_booking_for_league(
                        book_court_time=schemas.BookedCourtsTimes(**book_court_time),
                        season_start_date=request_body.startDate,
                        season_end_date=request_body.endDate,
                        category="series game ordinary",
                        level=division.get("level"),
                        sub_level=division.get("subLevel"),
                        club_id=club_id,
                        division_id=division_id,
                        league_name=league_name,
                        division_name=division.get("name"),
                        user=user,
                        user_details=user_details,
                        qt_info=qt_info,
                        qt_courts=qt_court_ids,
                    )
                    club_bookings_list.extend(new_booking_list)
                    club_activity_records_list.extend(new_activity_record_list)
                    event_log_list.extend(new_event_log_list)
    return club_bookings_list, club_activity_records_list, event_log_list


async def create_new_season_checking_overlap(
    new_season_data,
    new_divisions,
    previous_divisions,
    prev_sorted_divisions,
    previous_division_type,
    current_division_type,
    promotions_team_count,
    relegation_team_count,
    total_previous_divisions,
    request_body,
    club_id,
    league_name,
    user,
):
    league_id = request_body.leagueId
    series_data = await internal.get_league_full_info_from_db(league_id)
    league_type = series_data.get("leagueType", "NORMAL")
    booking_required = True if league_type == "NORMAL" else False
    user_details = await database.get_user_info_for_event_db(
        user_id=user[0], user_type=user[1]["user_type"]
    )
    club_time_zone = await internal.get_club_timezone(club_id)
    if not club_time_zone:
        club_time_zone = "UTC"
    (
        season_start_milliseconds,
        season_end_milliseconds,
    ) = await internal.get_season_start_end_milliseconds(
        request_body.startDate, request_body.endDate, club_time_zone
    )
    qt_info = await external_endpoint.qt_system_check(club_id)
    qt_court_ids = []
    if qt_info:
        qt_court_ids = list(qt_info["objects"].keys())
    with mongodb_client.start_session() as session:
        with session.start_transaction():
            try:
                new_season = await create_season_db(new_season_data, session)
                season_id = str(new_season.inserted_id)
                new_division_dict = {
                    division_info.get("level"): division_info
                    for division_info in new_divisions
                }

                for prev_division in previous_divisions:
                    prev_division.pop("bookedCourtsTimes")
                    key = prev_division.get("level")
                    new_division = new_division_dict.get(key)
                    if new_division:
                        updated_dict = {
                            key: value
                            for key, value in new_division.items()
                            if value is not None
                        }
                        prev_division.update(updated_dict)

                new_sorted_division = await move_team_in_division(
                    prev_sorted_divisions,
                    previous_division_type,
                    current_division_type,
                    promotions_team_count,
                    relegation_team_count,
                )
                for key, value in new_division_dict.items():
                    if key > total_previous_divisions:
                        new_sorted_division.append(value)

                if current_division_type == "Tree-Style":
                    for division in new_sorted_division:
                        if division["level"] != 1:
                            division["level"] = division["level"] // 2 + 1
                            division["subLevel"] = (
                                "a" if division["level"] % 2 == 0 else "b"
                            )
                if current_division_type == "Straight":
                    for division in new_sorted_division:
                        division["subLevel"] = None
                (
                    club_bookings_list,
                    club_activity_records_list,
                    event_log_list,
                ) = await create_new_sorted_division(
                    new_sorted_division=new_sorted_division,
                    season_id=season_id,
                    request_body=request_body,
                    session=session,
                    club_id=club_id,
                    league_name=league_name,
                    user=user,
                    booking=booking_required,
                )
                if booking_required:
                    for book_court_time in request_body.bookedExtraCourtsTimes:
                        (
                            new_booking_list,
                            new_activity_record_list,
                            new_event_log_list,
                        ) = await internal.create_bulk_booking_for_league(
                            book_court_time=book_court_time,
                            season_start_date=request_body.startDate,
                            season_end_date=request_body.endDate,
                            category="series game extra",
                            club_id=club_id,
                            season_id=season_id,
                            league_name=league_name,
                            user=user,
                            user_details=user_details,
                            qt_info=qt_info,
                            qt_courts=qt_court_ids,
                        )
                        club_bookings_list.extend(new_booking_list)
                        club_activity_records_list.extend(new_activity_record_list)
                        event_log_list.extend(new_event_log_list)
                    overlapping_booking = (
                        await internal.check_bulk_overlapping_activity(
                            club_id,
                            ["Book Court"],
                            season_start_milliseconds,
                            season_end_milliseconds,
                            club_activity_records_list,
                            club_time_zone,
                        )
                    )

                    if overlapping_booking:
                        exception_message = f"Overlap time with court booking with times {overlapping_booking}"
                        raise ValueError(exception_message)

                    await database.insert_booking_list_db(club_bookings_list, session)
                    await database.insert_activity_record_list_db(
                        club_activity_records_list, session
                    )
                    await database.create_multiple_event_logs_db(
                        event_log_list, session
                    )
                return {"_id": season_id}
            except ValueError as e:
                session.abort_transaction()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"message": f"{e}"},
                )
            except Exception as e:
                session.abort_transaction()
                utils.raise_exception(e=e)


async def create_new_season_from_previous(
    request_body: schemas.NewSeason,
    prev_season,
    previous_season_id,
    club_id,
    league_name,
    user,
):
    """
    create new season based on the table result of previous divisions.

    Args:
        request_body (str):  season data for new season
        prev_season (dict): season info for previous info
        previous_season_id (str): season_id for previous season
        club_id (str): identifier of club
        league_name (str): name of the league
        user: User details of the logged in user
    """

    previous_divisions = await database.get_division_info_list_for_season_from_db(
        previous_season_id
    )
    total_previous_divisions = len(previous_divisions)
    previous_division_type = prev_season.get("divisionType")
    season_dict = request_body.dict()
    promotions_team_count = prev_season.get("promotionTeamsCount")
    relegation_team_count = prev_season.get("relegationTeamsCount")
    total_change_team_count = promotions_team_count + relegation_team_count
    current_division_type = request_body.divisionType

    for division in previous_divisions:
        teams = division.get("teams")
        if (teams is None) or (len(teams) < total_change_team_count):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "message": "total teams in any division must be greater equal"
                    " than total of promotion team  and relegation team"
                },
            )

    new_season_data = schemas.LeagueSeason(**season_dict)
    new_divisions = season_dict["divisions"]

    if previous_division_type == "Tree-Style":
        for division in previous_divisions:
            level = 1
            if division.get("level") > 1:
                level = (division.get("level") - 1) * 2
                if division.get("subLevel") == "b" or division.get("subLevel") == "B":
                    level += 1
            division["level"] = level
            division["subLevel"] = None

    if current_division_type == "Tree-Style":
        for division in new_divisions:
            level = 1
            if division["level"] > 1:
                level = (division["level"] - 1) * 2
                if division["subLevel"] == "b" or division["subLevel"] == "B":
                    level += 1
            division["level"] = level
            division["subLevel"] = None

    prev_sorted_divisions = sorted(
        previous_divisions,
        key=lambda x: x.get("level") if x else 0,
    )
    return await create_new_season_checking_overlap(
        new_season_data=new_season_data,
        new_divisions=new_divisions,
        previous_divisions=previous_divisions,
        prev_sorted_divisions=prev_sorted_divisions,
        previous_division_type=previous_division_type,
        current_division_type=current_division_type,
        promotions_team_count=promotions_team_count,
        relegation_team_count=relegation_team_count,
        total_previous_divisions=total_previous_divisions,
        request_body=request_body,
        club_id=club_id,
        league_name=league_name,
        user=user,
    )


async def remove_season(season_id: str, session: Optional[ClientSession] = None):
    try:
        mongodb_client[DBInfo.database][CollInfo.season].update_one(
            {"_id": ObjectId(season_id)}, {"$set": {"removed": True}}, session=session
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def delete_season_of_league(league_id: str):
    try:
        mongodb_client[DBInfo.database][CollInfo.season].delete_one(
            {"leagueId": league_id, "draft": True}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_league_seasons_from_db(
    league_id: str, session: Optional[ClientSession] = None
):
    """
    Removes the seasons from the database that contains the league_id.

    Args:
        league_id (str): The unique identifier of the league.
        session (str): The session to use for the database transaction.

    Returns:
        dict or None: A dictionary containing the updated seasons information after removal, or None if no seasons
        were not found.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.season].update_many(
            {"leagueId": league_id},
            {"$set": {"removed": True}},
            session=session,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_season_and_related_entities(season_id: str):
    try:
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    await remove_season(season_id=season_id, session=session)
                    await internal.remove_season_divisions_and_related_entities(
                        season_id=season_id, session=session
                    )

                except Exception as e:
                    session.abort_transaction()
                    utils.raise_exception(e=e)
    except Exception as e:
        utils.raise_exception(e=e)


async def check_unschedule_and_un_book_for_season(
    prev_season_info: dict,
    prev_league_type: str,
    update_season_info: schemas.UpdateSeason,
):
    prev_season_dict = {
        "match_type": prev_season_info["matchType"],
        "teams_per_division": prev_season_info["teamsPerDivision"],
        "matches_per_team_per_week": prev_season_info["matchesPerTeamPerWeek"],
        "season_start_date": prev_season_info["startDate"],
        "season_end_date": prev_season_info["endDate"],
        "league_type": prev_league_type,
    }

    update_league_dict = {
        "match_type": update_season_info.matchType,
        "teams_per_division": update_season_info.teamsPerDivision,
        "matches_per_team_per_week": update_season_info.matchesPerTeamPerWeek,
        "season_start_date": update_season_info.startDate,
        "season_end_date": update_season_info.endDate,
        "league_type": update_season_info.leagueType,
    }

    if prev_season_dict != update_league_dict:
        return True
    return False


async def update_season_division(
    divisions,
    un_schedule_and_un_book,
    season_id,
    league_id,
    season_info,
    user,
    club_id,
    league_name,
    session,
    user_details,
    qt_info,
    qt_court_ids,
):
    club_bookings_list = []
    club_activity_records_list = []
    event_log_list = []
    for division in divisions:
        if division:
            division_id = division.id
            rebook = un_schedule_and_un_book
            if division_id:
                division_info = await internal.get_division_info_from_db(division_id)
                if not division_info:
                    raise ValueError(
                        f"Division not found for division id: {division_id}"
                    )
                division_data = schemas.UpdateDivision(
                    name=division.name,
                    level=division.level,
                    subLevel=division.subLevel,
                    levelRange=division.levelRange,
                    matchLength=division.matchLength,
                    pricePerTeam=division.pricePerTeam,
                )
                if division_info.get("matchLength", 60) != division.matchLength:
                    rebook = True
                if rebook:
                    division_data.bookedCourtsTimes = division.bookedCourtsTimes
                _ = await database.update_division_info_db(
                    division_id, division_data, session
                )

            else:
                create_division_data = schemas.Division(
                    seasonId=season_id,
                    leagueId=league_id,
                    name=division.name,
                    level=division.level,
                    subLevel=division.subLevel,
                    bookedCourtsTimes=division.bookedCourtsTimes,
                    levelRange=division.levelRange,
                    matchLength=division.matchLength,
                    pricePerTeam=division.pricePerTeam,
                )
                created_division_data = await internal.create_division_db(
                    create_division_data, session
                )
                division_id = str(created_division_data.inserted_id)
                rebook = True
            if rebook:
                for book_court_time in division.bookedCourtsTimes:
                    (
                        new_booking_list,
                        new_activity_record_list,
                        new_event_log_list,
                    ) = await internal.create_bulk_booking_for_league(
                        book_court_time=book_court_time,
                        season_start_date=season_info.get("startDate"),
                        season_end_date=season_info.get("endDate"),
                        category="series game ordinary",
                        level=division.level,
                        sub_level=division.subLevel,
                        club_id=club_id,
                        division_id=division_id,
                        league_name=league_name,
                        division_name=division.name,
                        user=user,
                        user_details=user_details,
                        qt_info=qt_info,
                        qt_courts=qt_court_ids,
                    )
                    club_bookings_list.extend(new_booking_list)
                    club_activity_records_list.extend(new_activity_record_list)
                    event_log_list.extend(new_event_log_list)
    return club_bookings_list, club_activity_records_list, event_log_list


async def update_league_season(
    season_id: str, update_season: schemas.UpdateSeason, club_id, user
):
    season_info = await internal.get_season_info_from_db(season_id)
    if not season_info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"message": f"No season with ID: {season_id} found."},
        )
    prev_number_of_division = season_info.get("numberOfDivisions")
    updated_number_of_division = update_season.numberOfDivisions
    if prev_number_of_division > updated_number_of_division:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Number of divisions must be greater or equal to current number of divisions"
            },
        )
    new_divisions_count = updated_number_of_division - prev_number_of_division
    new_division_data = 0
    divisions = update_season.divisions
    for division in divisions:
        if division:
            if not division.id:
                new_division_data += 1
    if new_divisions_count != 0 and new_division_data != new_divisions_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": f"Data required for {new_divisions_count - new_division_data} number of new divisions"
            },
        )

    league_id = season_info.get("leagueId")
    league_info = await internal.get_league_full_info_from_db(league_id)

    un_schedule_and_un_book = await check_unschedule_and_un_book_for_season(
        season_info, league_info.get("leagueType"), update_season
    )

    season_division_info_list = (
        await database.get_division_info_list_for_season_from_db(season_id)
    )

    season_division_ids = [
        division.get("_id") for division in season_division_info_list
    ]
    return await update_league_division_and_season_booking(
        season_id,
        season_info,
        season_division_ids,
        update_season,
        league_id,
        league_info,
        un_schedule_and_un_book,
        club_id,
        user,
    )


async def get_season_start_end_milliseconds(season_start, season_end, timezone_name):
    formatted_start_date = datetime.strptime(season_start, "%Y-%m-%d")

    club_timezone = pytz.timezone(timezone_name)

    # Localize the input datetime to the specified timezone
    season_start_datetime = club_timezone.localize(formatted_start_date)

    # Convert the future datetime to UTC time
    season_start_date_utc = season_start_datetime.astimezone(pytz.UTC)

    season_start_milliseconds = int(
        season_start_date_utc.replace(tzinfo=datetime_timezone.utc).timestamp() * 1000
    )

    formatted_end_date = datetime.strptime(season_end, "%Y-%m-%d")

    # Localize the input datetime to the specified timezone
    season_end_datetime = club_timezone.localize(formatted_end_date)

    # Calculate the date and time 23 hours, 59 minutes, and 59 seconds later
    future_datetime = season_end_datetime + timedelta(hours=23, minutes=59, seconds=59)

    # Convert the future datetime to UTC time
    season_end_date_utc = future_datetime.astimezone(pytz.UTC)

    season_end_milliseconds = int(
        season_end_date_utc.replace(tzinfo=datetime_timezone.utc).timestamp() * 1000
    )

    return season_start_milliseconds, season_end_milliseconds


async def update_league_division_and_season_booking(
    season_id,
    season_info,
    season_division_ids,
    update_season,
    league_id,
    league_info,
    un_schedule_and_un_book,
    club_id,
    user,
):
    try:
        user_details = await database.get_user_info_for_event_db(
            user_id=user[0], user_type=user[1]["user_type"]
        )
        qt_info = await external_endpoint.qt_system_check(club_id)
        qt_court_ids = []
        if qt_info:
            qt_court_ids = list(qt_info["objects"].keys())
        club_time_zone = await internal.get_club_timezone(club_id)
        if not club_time_zone:
            club_time_zone = "UTC"
        (
            season_start_milliseconds,
            season_end_milliseconds,
        ) = await internal.get_season_start_end_milliseconds(
            update_season.startDate,
            update_season.endDate,
            club_time_zone,
        )
    except Exception as e:
        utils.raise_exception(
            message=f"{e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    club_bookings_list = []
    club_activity_records_list = []
    event_log_list = []
    with mongodb_client.start_session() as session:
        with session.start_transaction():
            try:
                if un_schedule_and_un_book:
                    # remove matches for the season
                    await internal.remove_divisions_matches(
                        season_division_ids, session=session
                    )
                    # reset point table for the division in the season
                    await internal.remove_point_table_info_from_divisions(
                        season_division_ids, session=session
                    )
                    # remove bookings for season divisions
                    club_activity_records = (
                        await internal.get_all_activity_records_for_division_and_season(
                            [season_id], season_division_ids, session
                        )
                    )
                    await internal.remove_bookings_activity_for_series_division(
                        [activity.get("_id") for activity in club_activity_records],
                        session,
                    )

                # Create db object for creating league
                league_data = schemas.BaseCrudLeague(
                    name=update_season.name,
                    informationText=update_season.informationText,
                    rulesText=update_season.rulesText,
                    profilePic=update_season.profilePic,
                    leagueType=update_season.leagueType,
                )
                # Update Series League
                _ = await database.update_league_info_db(
                    league_id, league_data, session
                )

                # Create Db data object for creating league season
                season_data = schemas.UpdateLeagueSeason(
                    startDate=update_season.startDate,
                    endDate=update_season.endDate,
                    registrationStartDate=update_season.registrationStartDate,
                    registrationEndDate=update_season.registrationEndDate,
                    matchType=update_season.matchType,
                    sportType=update_season.sportType,
                    settings=update_season.settings,
                    divisionType=update_season.divisionType,
                    teamsPerDivision=update_season.teamsPerDivision,
                    numberOfDivisions=update_season.numberOfDivisions,
                    matchesPerTeamPerWeek=update_season.matchesPerTeamPerWeek,
                    promotionTeamsCount=update_season.promotionTeamsCount,
                    relegationTeamsCount=update_season.relegationTeamsCount,
                    bookedExtraCourtsTimes=update_season.bookedExtraCourtsTimes,
                )
                update_season_info = await database.update_season_info_db(
                    season_id, season_data, session
                )
                for book_court_time in update_season.bookedExtraCourtsTimes:
                    (
                        new_booking_list,
                        new_activity_record_list,
                        new_event_log_list,
                    ) = await internal.create_bulk_booking_for_league(
                        book_court_time=book_court_time,
                        season_start_date=update_season_info.get("startDate"),
                        season_end_date=update_season_info.get("endDate"),
                        category="series game extra",
                        club_id=club_id,
                        season_id=season_id,
                        league_name=update_season.name,
                        user=user,
                        user_details=user_details,
                        qt_info=qt_info,
                        qt_courts=qt_court_ids,
                    )
                    club_bookings_list.extend(new_booking_list)
                    club_activity_records_list.extend(new_activity_record_list)
                    event_log_list.extend(new_event_log_list)

                # Get the divisions for the seasons
                divisions = update_season.divisions
                if not divisions:
                    return season_id
                # Update division in db
                (
                    new_booking_list,
                    new_activity_record_list,
                    new_event_log_list,
                ) = await update_season_division(
                    divisions,
                    un_schedule_and_un_book,
                    season_id,
                    league_id,
                    season_info,
                    user,
                    club_id,
                    league_info.get("name"),
                    session,
                    user_details,
                    qt_info,
                    qt_court_ids,
                )
                if un_schedule_and_un_book:
                    club_bookings_list.extend(new_booking_list)
                    club_activity_records_list.extend(new_activity_record_list)
                    event_log_list.extend(new_event_log_list)
                if len(club_bookings_list) > 0:
                    overlapping_booking = (
                        await internal.check_bulk_overlapping_activity(
                            club_id,
                            ["Book Court"],
                            season_start_milliseconds,
                            season_end_milliseconds,
                            club_activity_records_list,
                            club_time_zone,
                        )
                    )
                    if overlapping_booking:
                        exception_message = f"Overlap time with court booking with times {overlapping_booking}"
                        raise ValueError(exception_message)
                    await database.insert_booking_list_db(club_bookings_list, session)
                    await database.insert_activity_record_list_db(
                        club_activity_records_list, session
                    )
                    await database.create_multiple_event_logs_db(
                        event_log_list, session
                    )
                return {"_id": season_id}
            except ValueError as e:
                session.abort_transaction()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT, detail={"message": f"{e}"}
                )

            except Exception as e:
                session.abort_transaction()
                utils.raise_exception(e=e)
