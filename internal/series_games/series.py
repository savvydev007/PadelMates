from typing import Any, Dict

from bson import ObjectId
from fastapi import HTTPException, status

import database
import external_endpoint
import internal
import schemas
import utils
from database import mongodb_client


async def create_new_season_checking_overlap_for_league(
    create_league, club_id, delete_slot, total_match_per_division, user, booking=True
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
            create_league.firstSeasonStartDate,
            create_league.firstSeasonEndDate,
            club_time_zone,
        )
    except Exception as e:
        utils.raise_exception(
            message=f"{e}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    with mongodb_client.start_session() as session:
        with session.start_transaction():
            try:
                league_id = create_league.leagueId

                # Create db object for creating league
                league_data = schemas.League(
                    name=create_league.name,
                    clubId=club_id,
                    profilePic=create_league.profilePic,
                    informationText=create_league.informationText,
                    rulesText=create_league.rulesText,
                    leagueType="NORMAL" if booking else "NO_BOOKINGS",
                )
                league_info = (
                    await internal.get_league_full_info_from_db(league_id)
                    if league_id
                    else None
                )
                if league_id and league_info:
                    # Update Series League Draft
                    await database.update_league_info_db(
                        league_id, league_data, session
                    )
                    await internal.delete_season_of_league(league_id)
                    await internal.delete_divisions_of_league(league_id)
                else:
                    # Create Series League
                    new_league = await internal.create_league_db(league_data, session)
                    # Get the inserted league id
                    league_id = str(new_league.inserted_id)

                # Create Db data object for creating league season
                season_data = schemas.LeagueSeason(
                    leagueId=league_id,
                    startDate=create_league.firstSeasonStartDate,
                    endDate=create_league.firstSeasonEndDate,
                    registrationStartDate=create_league.firstSeasonRegistrationStartDate,
                    registrationEndDate=create_league.firstSeasonRegistrationEndDate,
                    matchType=create_league.matchType,
                    sportType=create_league.sportType,
                    settings=create_league.settings,
                    divisionType=create_league.divisionType,
                    teamsPerDivision=create_league.teamsPerDivision,
                    numberOfDivisions=create_league.numberOfDivisions,
                    matchesPerTeamPerWeek=create_league.matchesPerTeamPerWeek,
                    promotionTeamsCount=create_league.promotionTeamsCount,
                    relegationTeamsCount=create_league.relegationTeamsCount,
                    bookedExtraCourtsTimes=create_league.bookedExtraCourtsTimes
                    if booking
                    else [],
                )

                # Create new Season
                new_season = await internal.create_season_db(season_data, session)
                season_id = str(new_season.inserted_id)
                club_bookings_list = []
                club_activity_records_list = []
                event_log_list = []
                if booking:
                    for book_court_time in create_league.bookedExtraCourtsTimes:
                        (
                            new_booking_list,
                            new_activity_record_list,
                            new_event_log_list,
                        ) = await internal.create_bulk_booking_for_league(
                            book_court_time=book_court_time,
                            season_start_date=create_league.firstSeasonStartDate or "",
                            season_end_date=create_league.firstSeasonEndDate or "",
                            category="series game extra",
                            club_id=club_id,
                            season_id=season_id,
                            league_name=create_league.name,
                            user=user,
                            user_details=user_details,
                            qt_info=qt_info,
                            qt_courts=qt_court_ids,
                        )
                        club_bookings_list.extend(new_booking_list)
                        club_activity_records_list.extend(new_activity_record_list)
                        event_log_list.extend(new_event_log_list)

                # Get the divisions for the seasons
                divisions = create_league.divisions

                # Insert each division in db
                division_id_list = []
                for division in divisions:
                    if division:
                        division_data = schemas.Division(
                            seasonId=season_id,
                            leagueId=league_id,
                            name=division.name,
                            pricePerTeam=division.pricePerTeam,
                            level=division.level,
                            subLevel=division.subLevel,
                            matchLength=division.matchLength,
                            bookedCourtsTimes=division.bookedCourtsTimes
                            if booking
                            else [],
                            levelRange=division.levelRange,
                        )
                    created_division_data = await internal.create_division_db(
                        division_data, session
                    )
                    division_id = str(created_division_data.inserted_id)
                    division_id_list.append(division_id)
                    if booking:
                        if division:
                            for book_court_time in division.bookedCourtsTimes:
                                (
                                    new_booking_list,
                                    new_activity_record_list,
                                    new_event_log_list,
                                ) = await internal.create_bulk_booking_for_league(
                                    book_court_time=book_court_time,
                                    season_start_date=create_league.firstSeasonStartDate,
                                    season_end_date=create_league.firstSeasonEndDate
                                    or "",
                                    category="series game ordinary",
                                    level=division.level,
                                    sub_level=division.subLevel,
                                    club_id=club_id,
                                    division_id=division_id,
                                    league_name=create_league.name,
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
                    await delete_extra_booking_of_series(
                        division_id_list,
                        delete_slot,
                        total_match_per_division,
                        session,
                    )
                return {"_id": league_id}
            except ValueError as e:
                session.abort_transaction()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"message": f"{e}"},
                )
            except Exception as e:
                session.abort_transaction()
                utils.raise_exception(e=e)


async def create_series_db(
    create_league: schemas.CreateLeague, user_id, user, booking=True
):
    divisions = create_league.divisions
    match_type = create_league.matchType
    teams_per_division = create_league.teamsPerDivision
    match_per_team_per_week = create_league.matchesPerTeamPerWeek
    total_week_needed = await internal.total_weeks_rounds(
        total_team=teams_per_division,
        match_per_week_per_team=match_per_team_per_week
        if match_per_team_per_week
        else 1,
        match_type=match_type,
    )
    delete_slot = False
    total_match_per_division = None

    if booking:
        for division in divisions:
            if division:
                await internal.check_booking_slot_for_league_divisions(
                    division.bookedCourtsTimes,
                    teams_per_division,
                    match_per_team_per_week if match_per_team_per_week else 1,
                    division.name if division.name else "",
                )

        total_match_per_division = await internal.total_match(
            create_league.teamsPerDivision, create_league.matchType
        )
        total_week_float = await internal.total_weeks_rounds_float(
            total_team=teams_per_division,
            match_per_week_per_team=match_per_team_per_week
            if match_per_team_per_week
            else 1,
            match_type=match_type,
        )
        delete_slot = False
        if total_week_float != total_week_needed:
            delete_slot = True

    season_end_date = await internal.get_season_end_date(
        create_league.firstSeasonStartDate, total_week_needed
    )
    create_league.firstSeasonEndDate = season_end_date

    return await create_new_season_checking_overlap_for_league(
        create_league=create_league,
        club_id=user_id,
        delete_slot=delete_slot,
        total_match_per_division=total_match_per_division,
        user=user,
        booking=booking,
    )


async def create_draft_series_db(
    create_draft_league: schemas.CreateDraftLeague, user_id
):
    try:
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    league_id = create_draft_league.leagueId

                    # Create db object for creating league
                    league_data = schemas.DraftLeague(
                        name=create_draft_league.name,
                        clubId=create_draft_league.clubId,
                        profilePic=create_draft_league.profilePic,
                        informationText=create_draft_league.informationText,
                        rulesText=create_draft_league.rulesText,
                        leagueType=create_draft_league.leagueType,
                        draft=True,
                    )

                    if league_id:
                        # Update Series League Draft
                        await database.update_league_info_db(
                            league_id, league_data, session
                        )
                        await internal.delete_season_of_league(league_id)
                        await internal.delete_divisions_of_league(league_id)

                    else:
                        # Create Series League as Draft
                        new_league = await internal.create_league_db(
                            league_data, session
                        )
                        # Get the inserted league id
                        league_id = str(new_league.inserted_id)

                    # Create Db data object for creating league season
                    season_data = schemas.DraftLeagueSeason(
                        leagueId=league_id,
                        startDate=create_draft_league.firstSeasonStartDate,
                        endDate=create_draft_league.firstSeasonEndDate,
                        registrationStartDate=create_draft_league.firstSeasonRegistrationStartDate,
                        registrationEndDate=create_draft_league.firstSeasonRegistrationEndDate,
                        matchType=create_draft_league.matchType,
                        sportType=create_draft_league.sportType,
                        settings=create_draft_league.settings,
                        divisionType=create_draft_league.divisionType,
                        teamsPerDivision=create_draft_league.teamsPerDivision,
                        numberOfDivisions=create_draft_league.numberOfDivisions,
                        matchesPerTeamPerWeek=create_draft_league.matchesPerTeamPerWeek,
                        promotionTeamsCount=create_draft_league.promotionTeamsCount,
                        relegationTeamsCount=create_draft_league.relegationTeamsCount,
                        draft=True,
                    )

                    # Create new Season
                    new_season = await internal.create_season_db(season_data, session)
                    season_id = str(new_season.inserted_id)

                    # Get the divisions for the seasons
                    divisions = create_draft_league.divisions

                    # Insert each division in db
                    if divisions:
                        for division in divisions:
                            if division:
                                division_data = schemas.DraftDivision(
                                    seasonId=season_id,
                                    leagueId=league_id,
                                    name=division.name,
                                    pricePerTeam=division.pricePerTeam,
                                    matchLength=division.matchLength,
                                    level=division.level,
                                    subLevel=division.subLevel,
                                    bookedCourtsTimes=division.bookedCourtsTimes,
                                    levelRange=division.levelRange,
                                    draft=True,
                                )
                                created_division_data = (
                                    await internal.create_division_db(
                                        division_data, session
                                    )
                                )

                            _ = str(created_division_data.inserted_id)
                    return league_id
                except Exception as e:
                    session.abort_transaction()
                    utils.raise_exception(e=e)
    except Exception as e:
        utils.raise_exception(e=e)


async def get_series_league_full_info_from_db(league_id: str):
    """Fetches the series info from db

    Args:
        league_id (str):  Unique id of the league in mongodb generated by fb

    Returns:
        Dict: All info of league in the form of a dict
    """
    try:
        result: Dict[str, Any] = dict()
        series_data = await internal.get_league_full_info_from_db(league_id)
    except Exception as e:
        utils.raise_exception(e=e)

    if series_data is None:
        utils.raise_exception(
            message=f"League not exist for the league id {league_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    try:
        result["_id"] = str(series_data.get("_id"))
        result["name"] = series_data.get("name")
        result["clubId"] = series_data.get("clubId")
        result["profilePic"] = series_data.get("profilePic")
        result["informationText"] = series_data.get("informationText")
        result["rulesText"] = series_data.get("rulesText")
        result["leagueType"] = series_data.get("leagueType", "NORMAL")
        result["draft"] = series_data.get("draft")
        timezone_name = await internal.get_club_timezone(series_data.get("clubId"))
        if not timezone_name:
            timezone_name = "UTC"
        result["timezone"] = timezone_name
        result["period"] = None
        result["status"] = None
        latest_season = await internal.series_games.season.get_latest_season_of_league(
            league_id
        )
        if latest_season:
            result["latestSeasonId"] = str(latest_season.get("_id"))
            season_start = latest_season.get("startDate")
            season_end = latest_season.get("endDate")
            period = {"startDate": season_start, "endDate": season_end}
            result["period"] = period
            result["status"] = await internal.check_season_status(
                season_start, season_end
            )
        # Get season list for the league
        season_data_list = await internal.get_season_list_full_info_from_db(league_id)
        result["seasons"] = season_data_list

        # Get the divisions of the seasons
        division_list = await internal.get_division_info_list_from_db(league_id)
        result["divisions"] = division_list
        for season in season_data_list:
            season["allMatchesPlayed"] = True
            season_id = season.get("_id")
            for division in division_list:
                division_id = division.get("_id")
                if division.get("seasonId") == season_id:
                    point_table = division.get("pointsTable")
                    match_played = await internal.check_all_match_played(division_id)
                    if not point_table or not match_played:
                        season["allMatchesPlayed"] = False
                        continue
        return result
    except Exception as e:
        utils.raise_exception(e=e)


async def get_series_league_list_info_from_db(club_id: str):
    """Fetches the list of league for club

    Args:
        club_id (str):  Club id

    Returns:
        List: List of League of a particular club
    """
    result = list()
    try:
        league_list = await internal.get_league_list_full_info_from_db(club_id)
    except Exception as e:
        utils.raise_exception(e=e)
    if not league_list:
        return []
    try:
        for league in league_list:
            league_data: Dict[str, Any] = dict()
            league_id = str(league.get("_id"))
            league_data["_id"] = league_id
            league_data["name"] = str(league.get("name"))
            league_data["draft"] = league.get("draft", False)
            league_data["leagueType"] = league.get("leagueType", "NORMAL")
            deletable = league_data["draft"]
            if league_data["draft"]:
                league_data["deletable"] = deletable
                result.append(league_data)
                continue
            latest_season = (
                await internal.series_games.season.get_latest_season_of_league(
                    league_id
                )
            )
            first_season_id = await internal.get_first_season_of_league(league_id)
            latest_season_id = ""
            if latest_season:
                latest_season_id = str(latest_season.get("_id"))
                league_data["latestSeasonId"] = latest_season_id
                season_start = latest_season.get("startDate")
                season_end = latest_season.get("endDate")
                period = {"startDate": season_start, "endDate": season_end}
                league_data["period"] = period
                league_data["status"] = await internal.check_season_status(
                    season_start, season_end
                )
                if (
                    first_season_id == latest_season_id
                    and league_data["status"] == "Upcoming"
                ):
                    deletable = True
                league_data["registrationStartDate"] = latest_season.get(
                    "registrationStartDate"
                )
                league_data["registrationEndDate"] = latest_season.get(
                    "registrationEndDate"
                )
            league_data["deletable"] = deletable
            division_list = await internal.get_division_info_list_from_db(league_id)
            league_data["roundScheduleGenerated"] = False
            for division in division_list:
                if division.get("seasonId") == latest_season_id:
                    points_table = division.get("pointsTable")
                    if points_table:
                        league_data["roundScheduleGenerated"] = True
                        break

            league_data["divisions"] = division_list
            result.append(league_data)
        return result
    except Exception as e:
        utils.raise_exception(e=e)


async def update_series_db(
    league_id: str, update_league: schemas.UpdateLeague, club_id, user
):
    try:
        with mongodb_client.start_session() as session:
            with session.start_transaction():
                try:
                    # Create db object for creating league
                    _ = schemas.BaseCrudLeague(
                        name=update_league.name,
                        clubId=update_league.clubId,
                        informationText=update_league.informationText,
                        rulesText=update_league.rulesText,
                        profilePic=update_league.profilePic,
                    )
                    # Create Series League

                    season_id = await internal.get_first_season_of_league(league_id)

                    # Create Db data object for creating league season
                    season_data = schemas.UpdateLeagueSeason(
                        leagueId=league_id,
                        startDate=update_league.firstSeasonStartDate,
                        endDate=update_league.firstSeasonEndDate,
                        registrationStartDate=update_league.firstSeasonRegistrationStartDate,
                        registrationEndDate=update_league.firstSeasonRegistrationEndDate,
                        matchType=update_league.matchType,
                        sportType=update_league.sportType,
                        settings=update_league.settings,
                        divisionType=update_league.divisionType,
                        teamsPerDivision=update_league.teamsPerDivision,
                        numberOfDivisions=update_league.numberOfDivisions,
                        matchesPerTeamPerWeek=update_league.matchesPerTeamPerWeek,
                        promotionTeamsCount=update_league.promotionTeamsCount,
                        relegationTeamsCount=update_league.relegationTeamsCount,
                        bookedExtraCourtsTimes=update_league.bookedExtraCourtsTimes,
                    )
                    if season_id:
                        # Update Season
                        season_info = await database.update_season_info_db(
                            season_id, season_data, session
                        )
                    for book_court_time in update_league.bookedExtraCourtsTimes:
                        book_court_extra = await internal.create_booking_for_league(
                            book_court_time=book_court_time,
                            season_start_date=season_info.get("startDate"),
                            season_end_date=season_info.get("endDate"),
                            category="series game extra",
                            club_id=club_id,
                            season_id=season_id,
                            session=session,
                            league_name=update_league.name,
                            user=user,
                        )
                        if not book_court_extra:
                            raise ValueError("Overlap time with court booking extra")
                    # Get the divisions for the seasons
                    divisions = update_league.divisions
                    if not divisions:
                        return league_id
                    # Insert each division in db
                    for division in divisions:
                        if division:
                            division_data = schemas.Division(
                                seasonId=season_id,
                                leagueId=league_id,
                                name=division.name,
                                level=division.level,
                                subLevel=division.subLevel,
                                bookedCourtsTimes=division.bookedCourtsTimes,
                                levelRange=division.levelRange,
                            )
                            created_division_data = await internal.create_division_db(
                                division_data, session
                            )
                            division_id = str(created_division_data.inserted_id)
                            for book_court_time in division.bookedCourtsTimes:
                                book_court = await internal.create_booking_for_league(
                                    book_court_time=book_court_time,
                                    season_start_date=season_info.get("startDate"),
                                    season_end_date=season_info.get("endDate"),
                                    category="series game ordinary",
                                    level=division.level,
                                    sub_level=division.subLevel,
                                    club_id=club_id,
                                    division_id=division_id,
                                    session=session,
                                    league_name=update_league.name,
                                    division_name=division.name,
                                    user=user,
                                )
                                if not book_court:
                                    raise ValueError("Overlap time with court booking")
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


async def delete_extra_booking_of_series(
    division_id_list, delete_slot, total_match_per_division, session
):

    for division_id in division_id_list:
        if delete_slot:
            club_activity_records = (
                await internal.get_all_activity_records_for_division(
                    division_id, session
                )
            )
            delete_club_activity = club_activity_records[total_match_per_division:]
            delete_ids = [
                ObjectId(activity.get("id")) for activity in delete_club_activity
            ]
            await internal.remove_bookings_activity_for_series_division(
                delete_ids, session
            )
