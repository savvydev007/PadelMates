from typing import List

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_bookings_info_dict_for_activity_records(
    activity_ids: List[ObjectId],
):
    # sourcery skip: reintroduce-else, swap-if-else-branches, use-named-expression
    """Get bookings info dict for activity records

    Args:
        activity_ids (List[ObjectId]): ObjectIds of activitys

    Returns:
        Dict: Bookings info
    """

    try:
        bookings_details = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                {"_id": {"$in": activity_ids}},
                {
                    "_id": 0,
                    "activity_id": {"$toString": "$_id"},
                    "title": 1,
                    "category": 1,
                    "creator_type": 1,
                    "created_by": 1,
                    "no_of_players": 1,
                    "booking_type": 1,
                },
            )
        )
        if not bookings_details:
            return {}

        # Convert bookings_details to Dict
        return {bookings["activity_id"]: bookings for bookings in bookings_details}

    except Exception as e:
        utils.raise_exception(e=e)


# try:
#     return (
#         await mongodb_client[DBInfo.database][CollInfo.bookings]
#         .aggregate(
#             [
#                 {
#                     "$match": {
#                         "activity_id": {"$in": activity_ids},
#                     },
#                 },
#                 {
#                     "$lookup": {
#                         "from": CollInfo.courts,
#                         "localField": "court_id",
#                         "foreignField": "_id",
#                         "as": "court",
#                     },
#                 },
#                 {
#                     "$unwind": "$court",
#                 },
#                 {
#                     "$lookup": {
#                         "from": CollInfo.users,
#                         "localField": "user_id",
#                         "foreignField": "_id",
#                         "as": "user",
#                     },
#                 },
#                 {
#                     "$unwind": "$user",
#                 },
#                 {
#                     "$lookup": {
#                         "from": CollInfo.slots,
#                         "localField": "slot_id",
#                         "foreignField": "_id",
#                         "as": "slot",
#                     },
#                 },
#                 {
#                     "$unwind": "$slot",
#                 },
#                 {
#                     "$lookup": {
#                         "from": CollInfo.activities,
#                         "localField": "activity_id",
#                         "foreignField": "_id",
#                         "as": "activity",
#                     },
#                 },
#                 {
#                     "$unwind": "$activity",
#                 },
#                 {
#                     "$project": {
#                         "court_id": 1,
#                         "court_name": "$court.name",
#                         "court_type": "$court.type",
#                         "user_id": 1,
#                         "user_name": "$user.name",
#                         "user_phone": "$user.phone",
#                         "slot_id": 1,
#                         "slot_start_time": "$slot.start_time",
#                         "slot_end_time": "$slot.end_time",
#                         "activity_id": 1,
#                         "activity_type": "$activity.type",
#                         "activity_name": "$activity.name",
#                         "activity_start_time": "$activity.start_time",
#                         "activity_end_time": "$activity.end_time",
#                     },
#                 },
#             ],
#         )
#         .to_list(1000)
#     )
# except Exception as e:
#     utils.raise_exception(e=e)


async def get_booking_details_db(activity_id: str):
    """Get booking details from database

    Args:
        activity_id (str): activity

    Returns:
        dict: booking details
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.bookings].find_one(
            {"_id": ObjectId(activity_id)}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_booking_details_for_notif_db(
    activity_id: str,
):
    """Get booking details from database

    Args:
        activity_id (str): activity
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.bookings].find_one(
            {"_id": ObjectId(activity_id)},
            {
                "_id": 0,
                "activity": 1,
                "activity_id": {"$toString": "$_id"},
                "created_by": 1,
                "creator_type": 1,
                "total_price": 1,
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def remove_club_booking(club_bookings_ids):
    try:
        mongodb_client[DBInfo.database][CollInfo.bookings].delete_many(
            {"_id": {"$in": club_bookings_ids}}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def insert_booking_list_db(booking_list, session=None):
    """Get activity record info from database

    Args:
        booking_list: list of bookings
        session: client session

    Returns:
        dict: activity record info
    """

    try:
        mongodb_client[DBInfo.database][CollInfo.bookings].insert_many(
            booking_list, session=session
        )
    except Exception as e:
        utils.raise_exception(e=e)
