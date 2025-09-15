from typing import List

import database
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def get_all_book_court_ordinary_activity_records_for_league_season(
    season_id: str, start_datetime: int, end_datetime: int, court_id: str
):
    divisions = await database.get_division_info_list_for_season_from_db(season_id)
    division_ids = [division["_id"] for division in divisions]
    try:
        query = {
            "divisionId": {"$in": division_ids},
            "court_ids": court_id,
            "start_datetime": {"$lt": end_datetime},
            "stop_datetime": {"$gt": start_datetime},
        }
        club_bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(query)
        )

        activity_ids = [str(booking.get("_id")) for booking in club_bookings]

        activity_records_query = {"activity_id": {"$in": activity_ids}}

        # Retrieve club_activity_records based on the modified query
        club_activity_records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                activity_records_query
            )
        )
        return club_activity_records

    except Exception as e:
        utils.raise_exception(e=e)
