from datetime import datetime, timedelta, timezone
from itertools import combinations
from typing import Any, Dict, List, Mapping, Sequence

from bson import ObjectId
from pymongo import ReturnDocument

import database
import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def overlap_check_for_slots(slot_id_1: str, slot_id_2: str):
    """Check if two slots have any overlaps or not

    Args:
        slot_id_1 (str): Slot ID 1
        slot_id_2 (str): Slot ID 2

    Returns:
        None: If there is no overlap.

    """

    try:
        # Get the slots from the database
        slot_1 = await internal.get_a_slot_from_db(slot_id_1)
        slot_2 = await internal.get_a_slot_from_db(slot_id_2)

        # Check if the slots exist or not
        assert slot_1 is not None, f"Slot Not Found with id: {slot_id_1}"
        assert slot_2 is not None, f"Slot Not Found with id: {slot_id_2}"

    except Exception as e:
        utils.raise_exception(e=e)

    # Convert the slot intervals to SlotInterval objects
    slot_1_intervals = [schemas.SlotInterval(**s) for s in slot_1["slot"]]
    slot_2_intervals = [schemas.SlotInterval(**s) for s in slot_2["slot"]]

    # Combine the slot intervals
    slots_to_check = slot_1_intervals + slot_2_intervals

    # print(f"\n\n Slots to Check: {slots_to_check}")

    # Check for overlaps
    overlapping_dict = await internal._overlap_check(slots_to_check)

    # If there is overlap, raise exception
    if overlapping_dict:
        utils.raise_exception(
            message=(
                f"There is OVERLAP BETWEEN slot '{slot_1['name']}' AND slot '{slot_2['name']}'. The slot ids are '{str(slot_1['_id'])}' and '{str(slot_2['_id'])}'. "
                f"The Overlapping Slot Intervals are: {overlapping_dict}"
            ),
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return None


async def empty_price_check_db(club_id: str, price_lists):
    """Check if all price for courts are provided.

    Args:
        club_id (str): Club ID
        price_lists
    """
    try:
        courts = list(
            mongodb_client[DBInfo.database][CollInfo.courts].find(
                {
                    "club_id": club_id,
                    "club_only": {"$ne": True},
                    "removed": {"$ne": True},
                },
            )
        )
        # court_ids = [str(item["_id"]) for item in courts]
        court_info = {str(item["_id"]): item.get("slot_duration") for item in courts}
        values = [
            item["slot_ids"].values() if "slot_ids" in item else []
            for item in price_lists
        ]

        slot_ids = [value for sublist in values for value in sublist]
        min_court_dict = {item: min(list(court_info[item])) for item in court_info}
        temp = []
        for item in court_info:
            temp.append(
                {
                    "slot_id": {"$in": slot_ids},
                    "court_id": item,
                    # "price": {"$gt": 0},
                    "interval_prices": {
                        "$exists": True,
                        "$not": {"$size": 0, "$elemMatch": {"price": {"$lte": 0}}},
                        "$elemMatch": {"duration": {"$gte": min_court_dict[item]}},
                    },  # Interval prices array has size greater than 0
                }
            )
        pipeline = [{"$match": {"$or": temp}}]
        pipeline.append({"$group": {"_id": "$price_list_id", "count": {"$sum": 1}}})  # type: ignore

        provided_prices = list(
            mongodb_client[DBInfo.database][CollInfo.prices].aggregate(pipeline)
        )

        price_count = {item["_id"]: item["count"] for item in provided_prices}
        court_number = len(list(court_info.keys()))
        for item in price_lists:
            item["_id"] = str(item["_id"])  # type: ignore
            if str(item["_id"]) in price_count:  # type: ignore
                actual_documents = price_count[str(item["_id"])]  # type: ignore
                expected_documents = court_number * len(item["slot_ids"])  # type: ignore
                item["price_warning"] = actual_documents != expected_documents  # type: ignore
            else:
                item["price_warning"] = True  # type: ignore
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_price_lists_from_db(club_id: str):
    """Get all price_lists of a club from the database.

    Args:
        club_id (str): Club ID

    Returns:
        List: A list of Price List documents of a club from the database.
    """

    try:
        price_lists = list(
            mongodb_client[DBInfo.database][CollInfo.price_lists].find(
                {"club_id": club_id}
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)

    # Check if any price field is empty
    await empty_price_check_db(club_id, price_lists)
    return price_lists


async def get_a_price_list_from_db(price_list_id: str):
    """Get a price_list from the database.

    Args:
        price_list_id (str): Price List ID

    Returns:
        Dict: A Price List document from the database.
    """

    try:
        price_list = mongodb_client[DBInfo.database][CollInfo.price_lists].find_one(
            {"_id": ObjectId(price_list_id)}
        )
        if price_list:
            price_list["_id"] = str(price_list["_id"])

        return price_list
    except Exception as e:
        utils.raise_exception(e=e)


async def add_price_list_in_db(request_body: schemas.PriceList, logged_in_user=None):
    """Add a Price List to the database.

    Args:
        request_body (schemas.PriceList): Price List Schema

    Returns:
        InsertOneResult: A MongoDB InsertOneResult object.
    """

    all_pricelists = await get_all_price_lists_from_db(request_body.club_id)

    if not all_pricelists:
        # the first pricelist of a club is always default and active
        request_body.default = True
        request_body.active = True

    else:
        # check if the pricelist to be added is default
        if request_body.default is True:
            utils.raise_exception(
                message="There can be only one default pricelist!",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        # exclude default pricelist from the list of all pricelists
        for price_list in all_pricelists[:]:
            if price_list["default"] is True:
                all_pricelists.remove(price_list)
                break

        # generate a list of tuples of start and end dates of all pricelists
        all_pricelists_start_end_dates = [
            (pricelist["start_date"], pricelist["end_date"])
            for pricelist in all_pricelists
        ]

        # add the start and end date of the pricelist to be added
        all_pricelists_start_end_dates.append(
            (request_body.start_date, request_body.end_date)
        )

        # check if the start date and end date of the pricelist to be added overlaps with any other pricelist
        overlaps = await utils.find_overlapping_intervals(
            all_pricelists_start_end_dates
        )

        if len(overlaps) > 0:
            utils.raise_exception(
                message="Start date and end date of the pricelist should not overlap with any other pricelist!",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

    # Get the ids of the slots
    slot_ids = request_body.slot_ids

    # Count the number of slots
    slot_count = len(slot_ids)

    if slot_count >= 15:
        utils.raise_exception(
            message="A price list can have a maximum of 15 slots!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    elif slot_count > 1:
        pairs = list(combinations(list(range(1, slot_count + 1)), 2))
        for slot_idx in pairs:
            slot_idx_1 = f"id_{slot_idx[0]}"
            slot_idx_2 = f"id_{slot_idx[1]}"
            await overlap_check_for_slots(slot_ids[slot_idx_1], slot_ids[slot_idx_2])

    try:
        doc = mongodb_client[DBInfo.database][CollInfo.price_lists].insert_one(
            request_body.dict()
        )

        dict_request_body = request_body.dict()
        # Fetch user details from the database
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        # Update before and after
        update_detail = {
            "before": None,
            "after": dict_request_body,
        }

        inserted_id = str(doc.inserted_id)
        club_id = dict_request_body.get("club_id", "NO_CLUB_ID")
        price_list_name = dict_request_body.get("name", "NO_NAME")

        # Add event logs
        await internal.create_event_log_doc_from_activity_record_doc(
            club_id=club_id,
            event_type="PRICE_LIST_ADD",
            source_title=price_list_name,
            source_id=inserted_id,
            source_type="Price_List",
            source_sub_type="",
            logged_in_user=logged_in_user,
            user_details=user_details,
            update_detail=update_detail,  # type: ignore
            description=f"Price List Created for {club_id} with name {price_list_name} and ID {inserted_id}.",
            impacted_users_detail=[],  # type: ignore
        )
        return doc
    except Exception as e:
        utils.raise_exception(e=e)


async def update_price_list_in_db(
    club_id: str,
    price_list_id: str,
    request_body: schemas.UpdatePriceList,
    logged_in_user=None,
):  # sourcery skip: hoist-if-from-if
    """Update a Price List in the database.

    Args:
        price_list_id (str): Price List ID
        request_body (schemas.UpdatePriceList): Update Price List Schema

    Returns:
        Dict: An updated Price List document from the database.
    """

    pricelist_to_be_updated = await get_a_price_list_from_db(price_list_id)
    if request_body.active is False:
        # get the price list to be made inactive

        # If the price list to be updated does not exist, then raise an exception
        if not pricelist_to_be_updated:
            utils.raise_exception(
                message="Price List to be updated does not exist!",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        # If the price list to be made inactive is default, then raise an exception
        if pricelist_to_be_updated["default"] is True and request_body.active is False:
            utils.raise_exception(
                message="Default price list cannot be made inactive!",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

    # if start date or end date is provided in the request body, then check for pricelist overlaps
    if request_body.start_date is not None:
        # get all pricelist of the club
        all_pricelists = await get_all_price_lists_from_db(club_id)

        # exclude default pricelist from the list of all pricelists
        for price_list in all_pricelists[:]:
            if price_list["default"] is True or price_list["_id"] == price_list_id:
                all_pricelists.remove(price_list)

        # generate a list of tuples of start and end dates of all pricelists
        all_pricelists_start_end_dates = [
            (pricelist["start_date"], pricelist["end_date"])
            for pricelist in all_pricelists
        ]

        # add the start and end date of the pricelist to be updated
        all_pricelists_start_end_dates.append(
            (request_body.start_date, request_body.end_date)
        )

        # check if the start date and end date of the pricelist to be added overlaps with any other pricelist
        overlaps = await utils.find_overlapping_intervals(
            all_pricelists_start_end_dates
        )

        if (len(overlaps) > 0) and pricelist_to_be_updated["default"] is False:
            utils.raise_exception(
                message="Start date and end date of the pricelist should not overlap with any other pricelist!",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

    # if slot ids are provided in the request body, then check for slot overlaps
    if request_body.slot_ids is not None:
        # Get the ids of the slots
        slot_ids = request_body.slot_ids

        # Count the number of slots
        slot_count = len(slot_ids)

        if slot_count >= 15:
            utils.raise_exception(
                message="A price list can have a maximum of 15 slots!",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        elif slot_count > 1:
            pairs = list(combinations(list(range(1, slot_count + 1)), 2))
            for slot_idx in pairs:
                slot_idx_1 = f"id_{slot_idx[0]}"
                slot_idx_2 = f"id_{slot_idx[1]}"
                await overlap_check_for_slots(
                    slot_ids[slot_idx_1], slot_ids[slot_idx_2]
                )

    try:
        doc = mongodb_client[DBInfo.database][CollInfo.price_lists].find_one_and_update(
            {"_id": ObjectId(price_list_id)},
            {"$set": request_body.dict(exclude_none=True)},
            return_document=ReturnDocument.BEFORE,
        )

        dict_request_body = request_body.dict()
        # Fetch user details from the database
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        # Update before and after
        update_detail = {
            "before": doc,
            "after": dict_request_body,
        }

        inserted_id = price_list_id
        club_id = doc.get("club_id", "NO_CLUB_ID")
        price_list_name = dict_request_body.get("name", "NO_NAME")

        # Add event logs
        await internal.create_event_log_doc_from_activity_record_doc(
            club_id=club_id,
            event_type="PRICE_LIST_UPDATE",
            source_title=price_list_name,
            source_id=inserted_id,
            source_type="Price_List",
            source_sub_type="",
            logged_in_user=logged_in_user,
            user_details=user_details,
            update_detail=update_detail,  # type: ignore
            description=f"Price List Updated for {club_id} with name {price_list_name} and ID {inserted_id}.",
            impacted_users_detail=[],  # type: ignore
        )
        return doc
    except Exception as e:
        utils.raise_exception(e=e)


async def remove_price_list_from_db(price_list_id: str, logged_in_user=None):
    """Remove a Price List from the database.

    Args:
        price_list_id (str): Price List ID

    Returns:
        Dict: The deleted Price List document from the database.
    """

    # get the price list to be deleted
    pricelist_to_be_updated = await get_a_price_list_from_db(price_list_id)

    # If the price list to be deleted does not exist, then raise an exception
    if not pricelist_to_be_updated:
        utils.raise_exception(
            message="Price List to be deleted does not exist!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # If the price list to be deleted is default, then raise an exception
    if pricelist_to_be_updated["default"] is True:
        utils.raise_exception(
            message="Default price list cannot be deleted!",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    try:
        doc = mongodb_client[DBInfo.database][CollInfo.price_lists].find_one_and_delete(
            {"_id": ObjectId(price_list_id)}
        )

        # Fetch user details from the database
        user_details = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        # Update before and after
        update_detail = {
            "before": doc,
            "after": None,
        }

        inserted_id = price_list_id
        club_id = doc.get("club_id", "NO_CLUB_ID")
        price_list_name = doc.get("name", "NO_NAME")

        # Add event logs
        await internal.create_event_log_doc_from_activity_record_doc(
            club_id=club_id,
            event_type="PRICE_LIST_DELETE",
            source_title=price_list_name,
            source_id=inserted_id,
            source_type="Price_List",
            source_sub_type="",
            logged_in_user=logged_in_user,
            user_details=user_details,
            update_detail=update_detail,  # type: ignore
            description=f"Price List Deleted for {club_id} with name {price_list_name} and ID {inserted_id}.",
            impacted_users_detail=[],  # type: ignore
        )
        return doc
    except Exception as e:
        utils.raise_exception(e=e)


async def get_active_pricelist_from_db(club_id: str, start_date: int, end_date: int):
    """
    Get the active price list for a club.

    Args:
        club_id (str): Club ID
        start_date (str): Start Date

    Returns:
        Dict: Active Price List document from the database.
    """
    try:
        # get the active non-default price list
        non_default_active_price_list = mongodb_client[DBInfo.database][
            CollInfo.price_lists
        ].find_one(
            {
                "club_id": club_id,
                "default": False,
                "active": True,
                # "end_date": {"$gt": start_date},
                "start_date": {"$lt": end_date},
                "end_date": {"$gt": start_date},
            }
        )

        # if no active non-default price list exists, then get the default price list
        if not non_default_active_price_list:
            default_price_list = mongodb_client[DBInfo.database][
                CollInfo.price_lists
            ].find_one(
                {
                    "club_id": club_id,
                    "default": True,
                    "start_date": {"$lt": end_date},
                    "end_date": {"$gt": start_date},
                }
            )

            if default_price_list is not None:
                default_price_list["_id"] = str(default_price_list["_id"])

            return default_price_list

        # if active non-default price list exists, then return it
        else:
            non_default_active_price_list["_id"] = str(
                non_default_active_price_list["_id"]
            )
            return non_default_active_price_list

    except Exception as e:
        utils.raise_exception(
            e=e,
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


async def extract_chains(data):
    chains = []
    visited = set()

    for slot in data:
        # Convert end_datetime to a datetime object
        end_datetime = datetime.fromtimestamp(slot["end_datetime"] / 1000)

        # Check if end_datetime's minute is 59
        if end_datetime.minute == 59:
            # Add an hour and set the minute and second to 0
            end_datetime = end_datetime + timedelta(hours=1)
            end_datetime = end_datetime.replace(minute=0, second=0)

            # Convert the updated end_datetime back to epoch time
            slot["end_datetime"] = int(end_datetime.timestamp() * 1000)

        # Skip if slot's start_datetime has already been visited
        if slot["start_datetime"] in visited:
            continue

        # Initialize chain with the first slot
        chain = [slot]
        visited.add(slot["start_datetime"])

        # See if the chain can be extended
        while True:
            lastSlot = chain[len(chain) - 1]
            nextSlot = next(
                (
                    s
                    for s in data
                    if s["start_datetime"] not in visited
                    and s["start_datetime"] == lastSlot["end_datetime"]
                ),
                None,
            )

            if nextSlot:
                chain.append(nextSlot)
                visited.add(nextSlot["start_datetime"])
            else:
                break

        # Only consider chains of at least two slots
        if len(chain) >= 1:
            chains.append(chain)

    return chains


async def calculate_price(current_court, chain, start_timestamp, duration_mins):
    price = 0.0

    remaining_mins = duration_mins
    current_time = start_timestamp

    for slot in chain:
        if current_time < slot["start_datetime"]:
            # Skip to next slot if the current time hasn't reached current slot yet
            continue

        if (
            slot["start_datetime"] <= current_time
            and current_time < slot["end_datetime"]
        ):
            # Calculate how many minutes fall within this slot
            slot_end = min(
                slot["end_datetime"], current_time + remaining_mins * 60 * 1000
            )
            duration_in_slot_mins = round((slot_end - current_time) / (60 * 1000))

            slot_price = 0
            slot_duration = 0
            # Remove invalid interval prices
            slot["interval_prices"] = [
                price_obj
                for price_obj in slot["interval_prices"]
                if (
                    price_obj["duration"] in current_court["slot_duration"]
                    and price_obj.get("price") is not None
                    and price_obj["price"] > 0
                )
            ]
            # Filter interval_prices to include only those durations found in currentCourt["slot_duration"]
            filtered_interval_prices = [
                price_obj
                for price_obj in slot["interval_prices"]
                if price_obj["duration"] in current_court["slot_duration"]
            ]

            if filtered_interval_prices:
                # Find the interval price with the closest duration to the slot duration
                closest_duration_price = min(
                    filtered_interval_prices,
                    key=lambda x: abs(x["duration"] - duration_in_slot_mins),  # type: ignore
                )
                slot_price = closest_duration_price["price"]
                slot_duration = closest_duration_price["duration"]

            # Add to the total price only if the slot price is greater than zero
            if slot_price > 0:
                price += (duration_in_slot_mins / slot_duration) * slot_price

            # Subtract the duration in this slot from the remaining minutes
            remaining_mins -= duration_in_slot_mins
            current_time += duration_in_slot_mins * 60 * 1000

            if remaining_mins == 0:
                # If we have used up all the minutes, no need to check remaining slots
                break

    return price


async def format_time(timestamp):
    date = datetime.utcfromtimestamp(timestamp / 1000)
    hours = date.hour
    minutes = date.minute
    return f"{hours:02}:{minutes:02}"


async def generate_slots(courts):
    result = []
    start_times_set = set()

    for currentCourt in courts:
        if "club_only" in currentCourt and currentCourt["club_only"]:
            continue
        currentCourt["available_slots"]: List[Dict[str, Any]] = sorted(currentCourt["available_slots"], key=lambda i: i["start_datetime"])  # type: ignore
        chains = await extract_chains(currentCourt["available_slots"])

        starttimes_durations = sorted(currentCourt.get("slot_duration", [60, 90, 120]))

        max_space_inbetween_bookings = currentCourt.get(
            "max_space_inbetween_bookings", 0
        )

        # Yet to establish what extractChains(club.availableSlots) should do
        starttimes_min_distance = currentCourt.get(
            "slot_min_distance",
            starttimes_durations[0] if 60 not in starttimes_durations else 30,
        )

        slot_id = chains[0][0]["slot_id"] if len(chains) > 0 else None
        court_name = currentCourt["name"]
        court_id = currentCourt["_id"]

        for chain in chains:
            start = chain[0]["start_datetime"]
            end = chain[len(chain) - 1]["end_datetime"]

            first_group = True
            start_timestamp = start

            while start_timestamp <= end:
                for duration_mins in starttimes_durations:
                    potential_end_timestamp = (
                        start_timestamp + duration_mins * 60 * 1000
                    )
                    next_start_timestamp = (
                        potential_end_timestamp + starttimes_durations[0] * 60 * 1000
                    )

                    if (
                        next_start_timestamp
                        > (end + (max_space_inbetween_bookings * 60 * 1000))
                        and potential_end_timestamp < end
                    ) or potential_end_timestamp > end:
                        continue

                    price = await calculate_price(
                        currentCourt, chain, start_timestamp, duration_mins
                    )
                    if price <= 0:
                        continue
                    slot = {
                        "courtName": court_name,
                        "courtId": court_id,
                        "slotId": slot_id,
                        "duration": duration_mins,
                        "price": price,
                        "startDatetime": datetime.utcfromtimestamp(
                            start_timestamp / 1000
                        ).isoformat(),
                        "endDatetime": datetime.utcfromtimestamp(
                            potential_end_timestamp / 1000
                        ).isoformat(),
                        "startTime": await format_time(start_timestamp),
                        "endTime": await format_time(potential_end_timestamp),
                        "startTimestamp": start_timestamp,
                        "endTimestamp": potential_end_timestamp,
                    }

                    result.append(slot)
                    start_times_set.add(start_timestamp)

                if first_group:
                    start_timestamp += starttimes_durations[0] * 60 * 1000
                    first_group = False
                else:
                    start_timestamp += starttimes_min_distance * 60 * 1000

    return {
        "allSlots": result,
        "uniqueStartTimes": sorted(list(start_times_set)),
        "originalCourts": courts,
    }


async def generate_slots_by_court_and_duration(courts, slot_duration):
    result = []
    start_times_set = set()

    for currentCourt in courts:
        if "club_only" in currentCourt and currentCourt["club_only"]:
            continue
        currentCourt["available_slots"]: List[Dict[str, Any]] = sorted(currentCourt["available_slots"], key=lambda i: i["start_datetime"])  # type: ignore
        chains = await extract_chains(currentCourt["available_slots"])

        starttimes_durations = sorted([slot_duration])

        max_space_inbetween_bookings = 100000

        # Yet to establish what extractChains(club.availableSlots) should do
        starttimes_min_distance = 30

        slot_id = chains[0][0]["slot_id"] if len(chains) > 0 else None
        court_name = currentCourt["name"]
        court_id = currentCourt["_id"]

        for chain in chains:
            start = chain[0]["start_datetime"]
            end = chain[len(chain) - 1]["end_datetime"]

            start_timestamp = start

            while start_timestamp <= end:
                for duration_mins in starttimes_durations:
                    potential_end_timestamp = (
                        start_timestamp + duration_mins * 60 * 1000
                    )
                    next_start_timestamp = (
                        potential_end_timestamp + starttimes_durations[0] * 60 * 1000
                    )

                    if (
                        next_start_timestamp
                        > (end + (max_space_inbetween_bookings * 60 * 1000))
                        and potential_end_timestamp < end
                    ) or potential_end_timestamp > end:
                        continue

                    price = await calculate_price(
                        currentCourt, chain, start_timestamp, duration_mins
                    )
                    if price <= 0:
                        continue
                    slot = {
                        "courtName": court_name,
                        "courtId": court_id,
                        "slotId": slot_id,
                        "duration": duration_mins,
                        "price": price,
                        "startDatetime": datetime.utcfromtimestamp(
                            start_timestamp / 1000
                        ).isoformat(),
                        "endDatetime": datetime.utcfromtimestamp(
                            potential_end_timestamp / 1000
                        ).isoformat(),
                        "startTime": await format_time(start_timestamp),
                        "endTime": await format_time(potential_end_timestamp),
                        "startTimestamp": start_timestamp,
                        "endTimestamp": potential_end_timestamp,
                    }

                    result.append(slot)
                    start_times_set.add(start_timestamp)

                # We allow custom time for any minute desired
                start_timestamp += starttimes_min_distance * 60 * 1000

    return {
        "allSlots": result,
        "uniqueStartTimes": sorted(list(start_times_set)),
        "originalCourts": courts,
    }


async def get_all_available_court_for_price_list(
    club_id: str, start_datetime: int, end_datetime: int
):
    """
    Get all available court for price list

    Args:
        club_id (str): club identifier
        start_datetime (int): start date time in milliseconds
        end_datetime (int): end date time in milliseconds
    Returns:
        dict
    """
    pipeline: List[Dict[str, Any]] = [
        {
            "$match": {
                "club_id": club_id,
                "start_date": {"$lte": end_datetime},
                "end_date": {"$gte": start_datetime},
            }
        },
        {"$project": {"price_id": {"$toString": "$_id"}}},
        {
            "$lookup": {
                "from": "club_prices",
                "localField": "price_id",
                "foreignField": "price_list_id",
                "as": "prices",
            }
        },
        {"$unwind": "$prices"},
        {"$match": {"prices.interval_prices.price": {"$gt": 0}}},
        {"$group": {"_id": "$prices.court_id"}},
        {
            "$addFields": {
                "_id": {
                    "$convert": {
                        "input": "$_id",
                        "to": "objectId",
                        "onError": None,
                        "onNull": None,
                    }
                }
            }
        },
        {
            "$lookup": {
                "from": "club_courts",
                "localField": "_id",
                "foreignField": "_id",
                "as": "court",
            }
        },
        {"$unwind": "$court"},
        {"$match": {"court.removed": {"$ne": True}}},
        {"$group": {"_id": None, "court_ids": {"$addToSet": {"$toString": "$_id"}}}},
        {"$project": {"_id": 0, "court_ids": 1}},
    ]

    # Execute the aggregation pipeline
    available_courts = list(
        mongodb_client[DBInfo.database][CollInfo.price_lists].aggregate(pipeline)
    )
    if len(available_courts) == 0:
        return set()
    return set(available_courts[0]["court_ids"])


async def get_week_day_wise_booking_hours(
    club_id: str, start_datetime: int, end_datetime: int
):
    """
    Get week day wise total booking hours

    Args:
        club_id (str): club identifier
        start_datetime (int): start date time in milliseconds
        end_datetime (int): end date time in milliseconds
    Returns:
        dict
    """
    pipeline: List[Dict[str, Any]] = [
        {
            "$match": {
                "club_id": club_id,
                "start_date": {"$lte": end_datetime},
                "end_date": {"$gte": start_datetime},
            }
        },
        {
            "$project": {
                "name": 1,
                "club_id": 1,
                "active": 1,
                "default": 1,
                "start_date": 1,
                "end_date": 1,
                "slot_ids": {"$objectToArray": "$slot_ids"},
            }
        },
        {"$unwind": "$slot_ids"},
        {
            "$lookup": {
                "from": "club_slots",
                "let": {"slot_id": {"$toObjectId": "$slot_ids.v"}},
                "pipeline": [{"$match": {"$expr": {"$eq": ["$_id", "$$slot_id"]}}}],
                "as": "slot_details",
            }
        },
        {"$unwind": "$slot_details"},
        {"$unwind": "$slot_details.slot"},
        {
            "$project": {
                "name": 1,
                "club_id": 1,
                "active": 1,
                "default": 1,
                "start_date": 1,
                "end_date": 1,
                "slot_id": "$slot_ids.v",
                "slot": "$slot_details.slot",
            }
        },
        {
            "$project": {
                "weekday": "$slot.weekday",
                "start_time": {
                    "$dateFromString": {
                        "dateString": {
                            "$concat": ["2023-01-01T", "$slot.start_time", ":00"]
                        },
                        "format": "%Y-%m-%dT%H:%M:%S",
                    }
                },
                "end_time": {
                    "$dateFromString": {
                        "dateString": {
                            "$concat": ["2023-01-01T", "$slot.end_time", ":00"]
                        },
                        "format": "%Y-%m-%dT%H:%M:%S",
                    }
                },
            }
        },
        {
            "$project": {
                "weekday": 1,
                "duration": {
                    "$divide": [
                        {"$subtract": ["$end_time", "$start_time"]},
                        60000,  # Convert milliseconds to hours
                    ]
                },
            }
        },
        {"$group": {"_id": "$weekday", "total_duration": {"$sum": "$duration"}}},
        {"$sort": {"_id": 1}},
    ]
    booking_hours_list = list(
        mongodb_client[DBInfo.database][CollInfo.price_lists].aggregate(pipeline)
    )

    week_day = {"Sun": 1, "Mon": 2, "Tue": 3, "Wed": 4, "Thu": 5, "Fri": 6, "Sat": 7}
    duration = {}
    for result in booking_hours_list:
        duration[week_day[result["_id"]]] = (
            result["total_duration"] if result["total_duration"] > 0 else 0
        )

    return duration
