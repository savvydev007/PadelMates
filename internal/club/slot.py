from collections import defaultdict
from datetime import datetime, timezone
from typing import List, Set

from bson import ObjectId
from intervaltree import Interval
from pymongo import ReturnDocument

import schemas
import utils
from CONSTANTS import SLOT_ORIGIN, CollInfo, DBInfo
from database import mongodb_client
from log import logger


async def convert_ms_to_hours_and_minutes(intervals_in_ms: List[Set[Interval]]):
    """Converts a list of intervals in milliseconds to a list of intervals in hours and minutes.

    Args:
        intervals_in_ms (List[Tuple[int, int]]): A list of intervals in milliseconds.

    Returns:
        List[Tuple[str, str]]: A list of intervals in hours and minutes.
    """

    try:
        hours_and_minutes = []
        for interval_set in intervals_in_ms:
            for interval in interval_set:
                start_time = datetime.fromtimestamp(
                    interval[0] / 1000.0, tz=timezone.utc
                )
                end_time = datetime.fromtimestamp(interval[1] / 1000.0, tz=timezone.utc)
                hours_and_minutes.append(
                    (start_time.strftime("%H:%M"), end_time.strftime("%H:%M"))
                )

        return hours_and_minutes

    except Exception as e:
        utils.raise_exception(e=e)


async def _overlap_check(slot: List[schemas.SlotInterval]):
    """Check if there are overlapping slot intervals for each day of the week.

    Args:

    slot List[Dict[str, List]]: A list of dictionary of slot intervals for each day of the week where the key
                            is the day of the week and the value is a list of slot intervals.

    Returns:

    Dict[str, List]: A dictionary of overlapping slot intervals for each day of the week where the key
                     is the day of the week and the value is a list of overlapping slot intervals.

    """

    try:
        # Adding intervals to a dictionary based on days of the week
        new_dict = defaultdict(list)
        # new_dict = {
        #     "Sat": [],
        #     "Sun": [],
        #     "Mon": [],
        #     "Tue": [],
        #     "Wed": [],
        #     "Thu": [],
        #     "Fri": []
        # }
        for s in slot:
            new_dict[s.weekday].append((s.start_time, s.end_time))

        # Finding overlapping intervals for each day of the week
        current_time = datetime.now(timezone.utc)
        overlapping_slots = {}

    except Exception as e:
        utils.raise_exception(e=e)

    for day, intervals in new_dict.items():
        if len(intervals) > 1:
            intervals_in_ms = await utils.slot_interval_to_ms(
                given_time=current_time, intervals=intervals
            )
            interval_overlaps = await utils.find_overlapping_intervals(intervals_in_ms)

            if len(interval_overlaps) > 0:
                overlaps_in_hrs_mins = await convert_ms_to_hours_and_minutes(
                    interval_overlaps
                )
                overlapping_slots[day] = overlaps_in_hrs_mins

    return overlapping_slots


async def get_all_slots_from_db(club_id: str, origin: SLOT_ORIGIN):
    """Get all slots of a club from the database based on origin.

    Args:
        club_id (str): Club ID
        origin (SLOT_ORIGIN): Origin of the slot (Discount Code/Price Slot/Membership)

    Returns:
        List: A list of slot documents of a club from the database.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.slots].find(
                {"club_id": club_id, "origin": origin}
            )
        )
        # for slot in slots:
        #     slot["_id"] = str(slot["_id"])

    except Exception as e:
        utils.raise_exception(e=e)


async def get_a_slot_from_db(slot_id: str):
    """Get a slot from the database.

    Args:
        slot_id (str): slot ID

    Returns:
        Dict: A slot document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.slots].find_one(
            {"_id": ObjectId(slot_id)}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def add_slot_in_db(request_body: schemas.Slot):
    """Add a slot to the database.

    Args:
        request_body (schemas.Slot): slot Schema

    Returns:
        InsertOneResult: A MongoDB InsertOneResult object.
    """

    # Check if there are overlapping slot intervals within the request_body
    overlapping_dict = await _overlap_check(request_body.slot)
    if overlapping_dict:
        utils.raise_exception(
            message="Time overlap between slots. Please edit slot times.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    try:
        return mongodb_client[DBInfo.database][CollInfo.slots].insert_one(
            request_body.dict()
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def update_slot_in_db(
    club_id: str, slot_id: str, request_body: schemas.UpdateSlot
):
    """Update a slot in the database.

    Args:
        slot_id (str): slot ID
        request_body (schemas.UpdateSlot): Update slot Schema

    Returns:
        Dict: An updated slot document from the database.
    """

    # Check if there are overlapping slot intervals within the request_body
    if request_body.slot is not None:
        overlapping_dict = await _overlap_check(request_body.slot)

        if overlapping_dict:
            logger.info(overlapping_dict)
            utils.raise_exception(
                message="Time overlap between slots. Please edit slot times.",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

    try:
        return mongodb_client[DBInfo.database][CollInfo.slots].find_one_and_update(
            {"_id": ObjectId(slot_id)},
            {"$set": request_body.dict(exclude_none=True)},
            return_document=ReturnDocument.AFTER,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def remove_slot_from_db(slot_id: str):
    """Remove a slot from the database.

    Args:
        slot_id (str): slot ID

    Returns:
        Dict: The deleted slot document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.slots].find_one_and_delete(
            {"_id": ObjectId(slot_id)}
        )
    except Exception as e:
        utils.raise_exception(e=e)
