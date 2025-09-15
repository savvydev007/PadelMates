from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.client_session import ClientSession

import database
import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def create_series_match_db(series_data: schemas.SeriesMatch, session=None):
    try:
        return mongodb_client[DBInfo.database][CollInfo.match].insert_one(
            series_data.dict(), session=session
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def check_round_schedule_match_exist(division_id: str):
    """Fetches the division info list from db

    Args:
        division_id (str):  division id in division

    Returns:
        bool: return round schedule match
    """

    try:
        division = mongodb_client[DBInfo.database][CollInfo.match].find_one(
            {"divisionId": division_id}
        )

        if division:
            return True
        else:
            return False
    except Exception as e:
        utils.raise_exception(e=e)


async def reschedule_series_games_match(match_id: str, new_booking_id: str):
    """
    Reschedules a series game match by updating the booking ID associated with the match.

    Args:
        match_id (str): The ID of the match to be rescheduled.
        new_booking_id (str): The new booking ID to be associated with the match.

    Returns:
        str or None: Returns the new booking ID if the rescheduling is successful,
        otherwise returns None.

    Raises:
        Exception: If there is an error during the rescheduling process.

    Note:
        This function checks the activity type of the new booking ID. If it is a "Book Court"
        activity and the corresponding booking is categorized as "series game extra", the match
        booking ID is updated with the new booking ID, and the new booking ID is returned. If the
        conditions are not met, it returns None. If any exceptions occur during the process,
        an exception is raised with detailed error information.
    """
    try:
        activity_record = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].find_one(
            {
                "_id": ObjectId(new_booking_id),
            }
        )
        if not activity_record:
            return None
        activity_type = activity_record.get("activity_type") if activity_record else ""
        # TODO: need to remove previous booking activity for series game
        if activity_type == "Book Court":
            activity_record_activity_id = (
                activity_record.get("activity_id") if activity_record else ""
            )
            if activity_record_activity_id:
                booking = mongodb_client[DBInfo.database][CollInfo.bookings].find_one(
                    {
                        "_id": ObjectId(activity_record_activity_id),
                    }
                )
                court_id = activity_record.get("court_ids")[0]
                court_info = await internal.get_court_info(court_id)
                court_name = court_info.get("name")
                if booking and booking.get("category") == "series game extra":
                    match_info = mongodb_client[DBInfo.database][
                        CollInfo.match
                    ].find_one_and_update(
                        {
                            "_id": ObjectId(match_id),
                        },
                        {
                            "$set": {
                                "bookingId": new_booking_id,
                                "startDatetime": activity_record.get("start_datetime")
                                if activity_record
                                else None,
                                "endDatetime": activity_record.get("end_datetime")
                                if activity_record
                                else None,
                                "courtId": court_id,
                                "courtName": court_name,
                                "unscheduledByType": None,
                                "unscheduledById": None,
                            }
                        },
                        return_document=ReturnDocument.BEFORE,
                    )
                    previous_activity_id = match_info.get("bookingId")
                    if not previous_activity_id:
                        return new_booking_id
                    previous_activity_info = await internal.get_one_activitydb(
                        previous_activity_id
                    )
                    if not previous_activity_info:
                        return new_booking_id
                    previous_bookings_info = await database.get_booking_details_db(
                        previous_activity_info.get("activity_id")
                    )
                    division_id = match_info.get("divisionId")
                    division_info = await internal.get_division_info_from_db(
                        division_id
                    )
                    season_id = division_info.get("seasonId")
                    mongodb_client[DBInfo.database][
                        CollInfo.bookings
                    ].find_one_and_update(
                        {"_id": ObjectId(activity_record_activity_id)},
                        {
                            "$set": {
                                "seasonId": season_id,
                            }
                        },
                    )
                    if previous_bookings_info.get("category") == "series game ordinary":
                        mongodb_client[DBInfo.database][
                            CollInfo.bookings
                        ].find_one_and_update(
                            {
                                "_id": ObjectId(
                                    previous_activity_info.get("activity_id")
                                ),
                            },
                            {
                                "$set": {
                                    "divisionId": "",
                                    "seasonId": season_id,
                                    "category": "series game extra",
                                }
                            },
                        )

                    season_id_of_club_booking = booking.get("seasonId")
                    division_id_of_season = match_info.get("divisionId")
                    if division_id_of_season:
                        division_info = await internal.get_division_info_from_db(
                            division_id_of_season
                        )
                        season_id_of_match = division_info.get("seasonId")

                        if (
                            season_id_of_club_booking != season_id_of_match
                            and season_id_of_match is not None
                        ):
                            mongodb_client[DBInfo.database][
                                CollInfo.bookings
                            ].update_one(
                                {"_id": ObjectId(activity_record_activity_id)},
                                {"$set": {"seasonId": season_id_of_match}},
                            )

                    return new_booking_id
        return None
    except Exception as e:
        utils.raise_exception(e=e)


async def get_reschedule_options_from_db(match_id: str):
    """
    Retrieves rescheduling options for a series game match from the database.

    Args:
        match_id (str): The ID of the series game match for which rescheduling options are sought.

    Returns:
        list of dict or None: A list of dictionaries representing available rescheduling options,
        each containing 'bookingId', 'start_datetime', 'end_datetime', 'courtId', and 'courtName'.
        Returns None if no rescheduling options are available for the given match ID.

    Raises:
        Exception: If there is an error during the retrieval process.
    """
    try:
        series_match = mongodb_client[DBInfo.database][CollInfo.match].find_one(
            {
                "_id": ObjectId(match_id),
            }
        )
        if series_match:
            division_id = series_match.get("divisionId")
            division_info = await internal.get_division_info_from_db(division_id)
            if division_info is None:
                raise Exception("Division info is not found in the database")
            season_id = division_info.get("seasonId")
            season_info = await internal.get_season_info_from_db(season_id)
            if season_info is None:
                raise Exception("Season info is not found in the database")

            current_datetime_in_milliseconds = (
                await utils.current_utc_timestamp_in_milliseconds()
            )
            league_id = division_info.get("leagueId")
            if league_id is None:
                raise Exception(
                    "League ID is not found in the court which should be in there to get club_id"
                )
            league_info = await internal.get_league_full_info_from_db(league_id)
            if league_info is None:
                raise Exception("League info is not found in the database")
            club_id = league_info.get("clubId")
            if club_id is None:
                raise Exception("Club ID is not found in the league info")
            club_timezone = await internal.get_club_timezone(club_id)
            if not club_timezone:
                club_timezone = "UTC"
            (
                season_start_date_milliseconds,
                season_end_date_milliseconds,
            ) = await internal.get_season_start_end_milliseconds(
                season_info.get("startDate"), season_info.get("endDate"), club_timezone
            )

            match_duration = division_info.get("matchLength")
            match_duration_to_milliseconds = match_duration * 60 * 1000
            max_start_datetime = max(
                int(season_start_date_milliseconds),
                int(current_datetime_in_milliseconds),
            )

            activity_records_of_club = list(
                mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                    {
                        "club_id": club_id,
                        "activity_type": "Book Court",
                        "$and": [
                            {"start_datetime": {"$gte": max_start_datetime}},
                            {"start_datetime": {"$lte": season_end_date_milliseconds}},
                            {
                                "$expr": {
                                    "$eq": [
                                        {
                                            "$subtract": [
                                                "$end_datetime",
                                                "$start_datetime",
                                            ]
                                        },
                                        match_duration_to_milliseconds,
                                    ]
                                }
                            },
                        ],
                    }
                )
            )
            booking_object_ids = [
                ObjectId(activity_record.get("activity_id"))
                for activity_record in activity_records_of_club
            ]
            bookings = list(
                mongodb_client[DBInfo.database][CollInfo.bookings].find(
                    {
                        "_id": {"$in": booking_object_ids},
                        "category": "series game extra",
                    }
                )
            )

            if len(bookings):
                booking_ids = [str(booking.get("_id")) for booking in bookings]
                if bookings:
                    # get all activity records from the list of IDs' of club_bookings
                    total_records = list(
                        mongodb_client[DBInfo.database][CollInfo.activity_records]
                        .find(
                            {
                                "activity_id": {"$in": booking_ids},
                            }
                        )
                        .sort("start_datetime", 1)
                    )

                    # Find the available records ID those are not booked in the series_match
                    activity_record_ids = [
                        str(record.get("_id")) for record in total_records
                    ]

                    series_matches = list(
                        mongodb_client[DBInfo.database][CollInfo.match].find(
                            {
                                "bookingId": {"$in": activity_record_ids},
                            }
                        )
                    )

                    assigned_activity_record_ids = [
                        str(match.get("bookingId")) for match in series_matches
                    ]

                    available_records_ids = list(
                        set(activity_record_ids) - set(assigned_activity_record_ids)
                    )

                    # Get all the records which are not present in the series_match
                    available_records = [
                        record
                        for record in total_records
                        if str(record.get("_id")) in available_records_ids
                    ]

                    # Getting all distinct court_ids from the available records
                    court_ids = list(
                        set(
                            [
                                ObjectId(record.get("court_ids")[0])
                                for record in available_records
                            ]
                        )
                    )
                    courts_of_available_records = list(
                        mongodb_client[DBInfo.database][CollInfo.courts].find(
                            {"_id": {"$in": court_ids}, "removed": {"$ne": True}}
                        )
                    )

                    # Data structure for the court_id and court_name
                    court_id_name_dict = {}
                    for court in courts_of_available_records:
                        court_id_name_dict[str(court.get("_id"))] = court.get("name")

                    # Data structure to create a response
                    if len(available_records):
                        available_times = []
                        for record in available_records:
                            data_dict = {}
                            data_dict["bookingId"] = str(record.get("_id"))
                            data_dict["start_datetime"] = record.get("start_datetime")
                            data_dict["end_datetime"] = record.get("end_datetime")
                            data_dict["courtId"] = record.get("court_ids")[0]
                            data_dict["courtName"] = court_id_name_dict.get(
                                record.get("court_ids")[0], ""
                            )
                            available_times.append(data_dict)
                        return available_times
        return None
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_round_schedule_matches(division_id: str, un_schedule_time: int = 0):
    """Get the roundSchedule match list for the division from db

    Args:
        division_id (str):  division id in division
        un_schedule_time (int): un_schedule_time in hours.
    Returns:
        list: return round schedules list
    """

    try:
        roundScheduleList = list()
        round_matches = mongodb_client[DBInfo.database][CollInfo.match].aggregate(
            [
                {"$match": {"divisionId": division_id}},
                {"$group": {"_id": "$scheduleRound", "matches": {"$push": "$$ROOT"}}},
                {"$sort": {"_id": 1}},
            ]
        )
        if round_matches:
            for round_match in round_matches:
                matches = round_match.get("matches")
                for match in matches:
                    match["_id"] = str(match["_id"])
                    match["code"] = ""
                    activity_records_id = match.get("bookingId")
                    if activity_records_id:
                        activity_info = await internal.get_one_activitydb(
                            activity_records_id
                        )
                        if activity_info:
                            booking_id = activity_info.get("activity_id")
                            booking_info = await internal.get_booking_info_db(
                                booking_id, activity="Book Court"
                            )
                            match["code"] = booking_info.get("code")
                    match_start_time = match["startDatetime"]
                    if match_start_time:
                        match[
                            "playerAbleToUnscheduleMatch"
                        ] = await check_player_can_unschedule(
                            un_schedule_time, match_start_time
                        )
                        match[
                            "playerAbleToReScheduleMatch"
                        ] = await check_player_can_unschedule(
                            un_schedule_time, match_start_time
                        )
                roundScheduleList.append(matches)
        return roundScheduleList
    except Exception as e:
        utils.raise_exception(e=e)


async def get_series_games_matches_for_divisions(
    division_ids: List[str],
    skip: Optional[int],
    limit: Optional[int],
    ascending: Optional[bool] = True,
):
    try:
        filter = {"divisionId": {"$in": division_ids}}
        exclude_fields = {"removed": 0, "notify": 0}
        pipeline: List[Dict[str, Any]] = [
            {"$match": filter},
            {"$project": exclude_fields},
        ]
        if ascending:
            pipeline.append({"$sort": {"startDatetime": 1}})
        else:
            pipeline.append({"$sort": {"startDatetime": -1}})
        if skip:
            pipeline.append({"$skip": skip})
        if limit:
            pipeline.append({"$limit": limit})

        return list(mongodb_client[DBInfo.database][CollInfo.match].aggregate(pipeline))

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_series_match_for_division(division_id: str, session=None):
    """Get the series match list for the division from db

    Args:
        division_id (str):  division id in division

    Returns:
        list: return round schedules list
    """
    try:
        series_matches = list(
            mongodb_client[DBInfo.database][CollInfo.match].find(
                {"divisionId": division_id, "removed": {"$ne": True}}, session=session
            )
        )
        for match in series_matches:
            match["_id"] = str(match.get("_id"))
        return series_matches
    except Exception as e:
        utils.raise_exception(e=e)


async def update_match_info(match_id: str, update_data: dict, session=None):
    """Update match for match id

    Args:
        match_id (str):  match id
        update_data (dict): update data.
        session: pymongo.client_session.ClientSession.
    Returns:
        Dict: Updated league Info
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.match].find_one_and_update(
            {"_id": ObjectId(match_id)},
            {"$set": update_data},
            return_document=ReturnDocument.AFTER,
            session=session,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def check_player_can_unschedule(unschedule_time: int, booking_start_time: int):
    """Check player can unSchedule and reSchedule a matches.

    Args:
        unschedule_time(int): unschedule time in hours
        booking_start_time (str):  start time milliseconds for booking start time
    Returns:
        bool: return true if
    """
    now = datetime.utcnow()
    last_time_to_unschedule = int(
        (now + timedelta(hours=unschedule_time)).timestamp() * 1000
    )
    if last_time_to_unschedule > booking_start_time:
        return False
    return True


async def check_all_match_played(division_id: str):
    """Check all matches is played in the division

    Args:
        division_id (str): unique identifier of division
    Returns:
        bool: return true if
    """
    series_matches = await get_all_series_match_for_division(division_id)

    for series_match in series_matches:
        sets = series_match.get("sets")
        if not sets:
            return False

    return True


async def check_teams_admin_payment(teams, player_id):
    team_ids = [team.get("teamId") for team in teams if team.get("status") != "PAID"]
    team_infos = await internal.get_team_list_by_id(team_ids)
    for team_info in team_infos:
        if team_info["adminId"] == player_id:
            return True
    return False


async def remove_league_matches_from_db(
    league_id: str, session: Optional[ClientSession] = None
):
    """
    Removes the matches from the database that contains the league_id.

    Args:
        league_id (str): The unique identifier of the league.
        session (str): The session to use for the database transaction.

    Returns:
        dict or None: A dictionary containing the updated matches information after removal, or None if no matches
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


async def remove_divisions_matches(
    division_ids: List[str], session: Optional[ClientSession] = None
):
    try:
        mongodb_client[DBInfo.database][CollInfo.match].update_many(
            {"divisionId": {"$in": division_ids}},
            {"$set": {"removed": True}},
            session=session,
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_series_match_by_activity_id(activity_record_id: str):
    """
    Get the matches by activity record id

    Args:
        activity_record_id (str): Activity record id of the booking
    Returns:
        dict or None: A dictionary containing the matches information.
    """
    series_match = mongodb_client[DBInfo.database][CollInfo.match].find_one(
        {"bookingId": activity_record_id}
    )
    return series_match


async def update_team_name_in_matches(
    team_id: str, team_name: str, session: Optional[ClientSession] = None
):
    try:
        # update team name in teams list
        mongodb_client[DBInfo.database][CollInfo.match].update_many(
            {
                "teams": {"$elemMatch": {"teamId": team_id}},
                "removed": {"$ne": True},
            },
            {"$set": {"teams.$[elem].teamName": team_name}},
            array_filters=[{"elem.teamId": team_id}],
            session=session,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def schedule_series_games_match_without_booking(
    match_id: str, start_datetime: int, match_length: int
):
    """
    Schedules a series game match for league with league type NO_BOOKINGS

    Args:
        match_id (str): The ID of the match to be scheduled.
        start_datetime (int): start datetime for new match
        match_length (int): duration of match
    Returns:
        str or None: Returns the new booking ID if the rescheduling is successful,
        otherwise returns None.

    Raises:
        Exception: If there is an error during the rescheduling process.

    """
    try:
        end_datetime = start_datetime + match_length * 60 * 1000
        match_info = mongodb_client[DBInfo.database][
            CollInfo.match
        ].find_one_and_update(
            {
                "_id": ObjectId(match_id),
            },
            {
                "$set": {
                    "startDatetime": start_datetime,
                    "endDatetime": end_datetime,
                    "unscheduledByType": None,
                    "unscheduledById": None,
                }
            },
            return_document=ReturnDocument.BEFORE,
        )

        return match_info
    except Exception as e:
        utils.raise_exception(e=e)


async def get_series_match_from_db(match_id: str):
    """
    Get match info from the db

    Args:
        match_id (str): The ID of the series game match.

    Returns:
        dict or None: Series match details

    """
    try:
        series_match = mongodb_client[DBInfo.database][CollInfo.match].find_one(
            {
                "_id": ObjectId(match_id),
            }
        )
        return series_match
    except Exception as e:
        utils.raise_exception(e=e)
