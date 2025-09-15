import datetime
from collections import defaultdict
from typing import Any, Dict, List, Optional, Union

import pytz
from bson import ObjectId

import database
import internal
import utils
from CONSTANTS import STATISTICS_INPUT_DURATION_TYPES, CollInfo, DBInfo
from database import (
    get_active_default_price_list_for_club_id_db,
    get_activity_record_from_activity_id,
    get_club_full_info_from_db,
    get_courts_for_club_id_db,
    get_player_users_mongo_id_name_photo,
    get_prices_for_courts_ids_db,
    get_slots_from_db,
    get_transaction_info_by_source_id,
    mongodb_client,
)


async def count_statistics_for_specific_time_range_from_db(
    club_id: str,
    start_time: int,
    end_time: int,
    selected_duration: STATISTICS_INPUT_DURATION_TYPES,
    statistics_type: str,
    user_timezone: str,
):
    """
    Count statistics for a specific time range from the database.

    Args:
        club_id (str): The ID of the club for which statistics are calculated.
        start_time (int): The start timestamp of the time range.
        end_time (int): The end timestamp of the time range.
        selected_duration (STATISTICS_INPUT_DURATION_TYPES): The duration type for which statistics are calculated.
        statistics_type (str): The type of statistics to be calculated.

    Returns:
        dict or None: Calculated statistics for the specified time range, or None if an error occurs.
    """

    try:
        # Retrieve club information and timezone
        club_info = await get_club_full_info_from_db(club_id)
        club_timezone = pytz.timezone(club_info["timezone"])

        user_timezone_obj = pytz.timezone(user_timezone)

        # Create a fixed time for comparison
        fixed_time = datetime.datetime(2023, 1, 1, 12, 0, 0)

        # Convert the fixed time to both time zones
        user_timezone_fixed_time = user_timezone_obj.localize(fixed_time)
        club_timezone_fixed_time = club_timezone.localize(fixed_time)

        # Calculate the time difference in minutes
        time_difference_seconds = int(
            (club_timezone_fixed_time - user_timezone_fixed_time).total_seconds()
        )

        input_start_time = start_time
        input_end_time = end_time

        start_time = start_time + (time_difference_seconds * 1000)
        end_time = (end_time - 1000) + (time_difference_seconds * 1000)

        # Calculate time duration and the start time of the previous period
        time_duration = end_time - start_time
        previous_period_start_time = start_time - time_duration

        # Retrieve activity records from the database for the specified time range
        records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "club_id": club_id,
                    "start_datetime": {"$gte": previous_period_start_time},
                    "end_datetime": {"$lte": end_time + 1000},
                }
            )
        )

        # Convert timestamps to user's timezone and add formatted datetime fields to records
        for record in records:
            utc_start_datetime = datetime.datetime.utcfromtimestamp(
                record["start_datetime"] / 1000
            )
            utc_end_datetime = datetime.datetime.utcfromtimestamp(
                record.get("end_datetime") / 1000
            )
            user_timezone_start_datetime = utc_start_datetime.replace(
                tzinfo=pytz.utc
            ).astimezone(club_timezone)
            user_timezone_end_datetime = utc_end_datetime.replace(
                tzinfo=pytz.utc
            ).astimezone(club_timezone)
            record["formatted_start_datetime"] = user_timezone_start_datetime
            record["formatted_end_datetime"] = user_timezone_end_datetime

        # Separate records for the previous period and the current period
        previous_period_records = list(
            filter(lambda record: record["start_datetime"] < start_time, records)
        )

        # Initialize variables for calculating previous period total prices
        previous_period_total_price = 0
        previous_period_bookings_total_price = 0
        previous_period_matches_total_price = 0
        previous_period_trainings_total_price = 0
        previous_period_tournaments_total_price = 0

        # Calculate previous period total prices if there are previous period records
        if len(previous_period_records):
            (
                previous_total_online_payment,
                _,
                __,
            ) = await get_online_and_offline_transaction(previous_period_records)
            previous_activity_type_records = await get_filtered_activity_type_records(
                previous_period_records
            )
            (
                previous_period_total_price,
                previous_period_bookings_total_price,
                previous_period_matches_total_price,
                previous_period_trainings_total_price,
                previous_period_tournaments_total_price,
            ) = await get_previous_period_activities_details(
                previous_activity_type_records, club_timezone=club_timezone
            )

        # Separate records for the current period
        current_period_records = list(
            filter(lambda record: record["start_datetime"] >= start_time, records)
        )

        # Continue processing for the current period if there are current period records
        if len(current_period_records):
            # Retrieve and organize activity type records for the current period
            activity_type_records = await get_filtered_activity_type_records(
                current_period_records
            )

            # Retrieve detailed information for each type of activity
            bookings_records = activity_type_records.get("Book Court")
            bookings = await get_bookings(
                booking_records=bookings_records, club_timezone=club_timezone
            )

            match_records = activity_type_records.get("Match")

            full_matches_records = await get_full_matches_records(
                activity_type_records.get("Match")
            )

            (
                training_records,
                trainings,
                full_trainings_records,
                full_trainings,
            ) = await get_full_trainings_records(
                full_trainings_records=activity_type_records.get("Training"),
                club_timezone=club_timezone,
            )

            (
                tournaments_records,
                tournaments,
                full_tournaments_records,
                full_tournaments,
            ) = await get_full_tournaments_records(
                full_tournaments_records=activity_type_records.get("Tournament"),
                club_timezone=club_timezone,
            )

            # Generate time slots for the entire day
            time_slots_fixture = await utils.generate_time_slots_fixture_for_provided_time_with_hours_and_minutes(
                "00:00", "23:31"
            )

            # Retrieve club courts and their IDs
            club_courts = await get_courts_for_club_id_db(club_id)
            club_courts_ids = [str(court["_id"]) for court in club_courts]

            # Calculate and return operational statistics if the type is "operational"
            if statistics_type == "operational":
                operational_data = await calculated_operation_statistics_for_club(
                    club_id, input_start_time, input_end_time, user_timezone
                )

                # Calculate bookings count and the hottest time slots for the current period
                bookings_count, hottest_time_slots_fixture = await get_counts_per_day(
                    time_slots_fixture=time_slots_fixture,
                    data_list=current_period_records,
                    start_time=start_time,
                    end_time=end_time,
                    is_bookings=True,
                )

                # Calculate full matches count and the hottest time slots for the current period
                (
                    full_matches_count,
                    hottest_time_slots_fixture,
                ) = await get_counts_per_day(
                    time_slots_fixture=time_slots_fixture,
                    data_list=full_matches_records,
                    start_time=start_time,
                    end_time=end_time,
                )

                # Calculate full trainings count and the hottest time slots for the current period
                (
                    full_trainings_count,
                    hottest_time_slots_fixture,
                ) = await get_counts_per_day(
                    time_slots_fixture=time_slots_fixture,
                    data_list=full_trainings_records,
                    start_time=start_time,
                    end_time=end_time,
                    is_trainings=True,
                )

                # Calculate full tournaments count and the hottest time slots for the current period
                (
                    full_tournaments_count,
                    hottest_time_slots_fixture,
                ) = await get_counts_per_day(
                    time_slots_fixture=time_slots_fixture,
                    data_list=full_tournaments_records,
                    start_time=start_time,
                    end_time=end_time,
                    is_tounaments=True,
                )

                # Organize the calculated counts into a dictionary
                data = {
                    "bookings_count": bookings_count,
                    "full_matches_count": full_matches_count,
                    "full_trainings_count": full_trainings_count,
                    "full_tournaments_count": full_tournaments_count,
                }

                # Format the data for the selected duration and obtain additional information
                formatted_data = await format_data_for_selected_duration(
                    club_id=club_id,
                    club_courts_ids=club_courts_ids,
                    club_timezone=club_timezone,
                    start_time=start_time,
                    end_time=end_time,
                    selected_duration=selected_duration,
                    data=data,
                    hottest_time_slots=hottest_time_slots_fixture,
                )

                # Return the formatted data for operational statistics
                formatted_data.update(operational_data)
                return formatted_data
            else:
                (
                    current_total_online_payment,
                    current_total_offline_payment,
                    current_total_offline_payment_info,
                ) = await get_online_and_offline_transaction(current_period_records)
                # Calculate and return operational statistics if the type is "financial"

                # Retrieve full match records and calculate counts and total price
                matches = await get_full_matches(
                    full_match_records=match_records, club_timezone=club_timezone
                )
                (
                    full_matches_count,
                    full_matches_total_price,
                ) = await get_bookings_and_matches_total_price(data_list=matches)

                # Retrieve and calculate counts and total price for full trainings
                (
                    full_trainings_count,
                    full_trainings_total_price,
                ) = await get_trainings_and_tournaments_total_price(data_list=trainings)

                # Retrieve and calculate counts and total price for full tournaments
                (
                    full_tournaments_count,
                    full_tournaments_total_price,
                ) = await get_trainings_and_tournaments_total_price(
                    data_list=tournaments
                )

                # Retrieve and calculate counts and total price for bookings
                (
                    bookings_count,
                    bookings_total_price,
                ) = await get_bookings_and_matches_total_price(data_list=bookings)

                # Calculate the total price for all activities
                total_price = round(
                    bookings_total_price
                    + full_matches_total_price
                    + full_trainings_total_price
                    + full_tournaments_total_price,
                    1,
                )

                # Calculate percentage changes for total prices and individual activities
                total_price_percentage = await calculate_percentage_change(
                    previous_period_total_price, total_price
                )

                bookings_total_price_percentage = await calculate_percentage_change(
                    previous_total_online_payment, current_total_online_payment
                )

                full_matches_total_price_percentage = await calculate_percentage_change(
                    previous_period_matches_total_price, full_matches_total_price
                )

                full_trainings_total_price_percentage = (
                    await calculate_percentage_change(
                        previous_period_trainings_total_price,
                        full_trainings_total_price,
                    )
                )

                full_tournaments_total_price_percentage = (
                    await calculate_percentage_change(
                        previous_period_tournaments_total_price,
                        full_tournaments_total_price,
                    )
                )

                # Organize counts into a dictionary for further processing
                data = {
                    "bookings_count": bookings_count,
                    "full_matches_count": full_matches_count,
                    "full_trainings_count": full_trainings_count,
                    "full_tournaments_count": full_tournaments_count,
                }

                # Format data for the selected duration and obtain additional information
                formatted_data = await format_data_for_selected_duration(
                    club_id=club_id,
                    club_courts_ids=club_courts_ids,
                    club_timezone=club_timezone,
                    start_time=start_time,
                    end_time=end_time,
                    total_price=total_price,
                    selected_duration=selected_duration,
                    data=data,
                )

                # Return a dictionary containing various statistics for non-operational type
                return {
                    "total_price": total_price,
                    "bookings_total_price": current_total_online_payment,
                    "full_matches_total_price": full_matches_total_price,
                    "full_trainings_total_price": full_trainings_total_price,
                    "full_tournaments_total_price": full_tournaments_total_price,
                    "total_online_payment": current_total_online_payment,
                    "total_offline_payment": current_total_offline_payment,
                    "total_offline_payment_info": current_total_offline_payment_info,
                    "total_price_percentage": (
                        f"{total_price_percentage}%"
                        if total_price_percentage
                        else "N/A"
                    ),
                    "bookings_total_price_percentage": (
                        f"{bookings_total_price_percentage}%"
                        if bookings_total_price_percentage
                        else "N/A"
                    ),
                    "full_matches_total_price_percentage": (
                        f"{full_matches_total_price_percentage}%"
                        if full_matches_total_price_percentage
                        else "N/A"
                    ),
                    "full_trainings_total_price_percentage": (
                        f"{full_trainings_total_price_percentage}%"
                        if full_trainings_total_price_percentage
                        else "N/A"
                    ),
                    "full_tournaments_total_price_percentage": (
                        f"{full_tournaments_total_price_percentage}%"
                        if full_tournaments_total_price_percentage
                        else "N/A"
                    ),
                    "bookings_count": formatted_data.get("bookings_count", {}),
                    "full_matches_count": formatted_data.get("full_matches_count", {}),
                    "full_trainings_count": formatted_data.get(
                        "full_trainings_count", {}
                    ),
                    "full_tournaments_count": formatted_data.get(
                        "full_tournaments_count", {}
                    ),
                }
        return None
    except Exception as e:
        utils.raise_exception(e=e)


async def format_time_key(selected_duration: str, dt: datetime.datetime):
    """
    Format a datetime object based on the selected duration.

    Args:
        selected_duration (str): The selected duration ("day", "week", "month", or "year").
        dt (datetime.datetime): The datetime object to be formatted.

    Returns:
        str: The formatted time key based on the selected duration.
    """

    if selected_duration == "day":
        # Format for day: HH:00 (hour in 24-hour format)
        return f"{dt.time().hour:02}:00"
    elif selected_duration == "week":
        # Format for week: Full weekday name
        return dt.strftime("%A")
    elif selected_duration == "month":
        # Format for month: Day of the month (zero-padded)
        return f"{dt.date().day:02}"
    elif selected_duration == "year":
        # Format for year: Full month name
        return dt.strftime("%B")


async def count_bookable_slots(club_id: str, club_courts_ids: List[str]):
    """
    Count and organize bookable slots for specified courts in a club.

    Args:
        club_id (str): The ID of the club for which bookable slots are calculated.
        club_courts_ids (List[str]): List of court IDs for which bookable slots are calculated.

    Returns:
        dict: A dictionary containing organized bookable slots data for each court.
    """

    try:
        # Get active default price list and relevant information for the club
        active_default_club_price_list = (
            await get_active_default_price_list_for_club_id_db(club_id)
        )
        active_default_club_slots = active_default_club_price_list["slot_ids"]
        active_price_list_id = str(active_default_club_price_list["_id"])

        # Get prices for the specified courts and price list
        court_prices = await get_prices_for_courts_ids_db(
            club_id=club_id,
            court_ids=club_courts_ids,
            price_list_id=active_price_list_id,
        )

        # Organize court slots into a fixture dictionary
        court_slots_fixture: Dict[str, List] = {
            price["court_id"]: [] for price in court_prices
        }
        for price in court_prices:
            slots_list_for_court = court_slots_fixture[price["court_id"]]
            if price["slot_id"] not in slots_list_for_court:
                slots_list_for_court.append(price["slot_id"])
            court_slots_fixture[price["court_id"]] = slots_list_for_court

        # Get slot information from the database
        slot_ids = [ObjectId(value) for key, value in active_default_club_slots.items()]
        slots = await get_slots_from_db(slot_ids)

        # Organize slots into a fixture dictionary
        slots_fixture = {}
        for slot in slots:
            weekly_schema = {
                "Mon": "Monday",
                "Tue": "Tuesday",
                "Wed": "Wednesday",
                "Thu": "Thursday",
                "Fri": "Friday",
                "Sat": "Saturday",
                "Sun": "Sunday",
            }
            final_hours_counts_per_day: Dict[str, List[Union[int, str]]] = {
                "Monday": [],
                "Tuesday": [],
                "Wednesday": [],
                "Thursday": [],
                "Friday": [],
                "Saturday": [],
                "Sunday": [],
            }
            for item in slot["slot"]:
                if item["status"]:
                    weekday = item["weekday"]
                    start_hour = int(item["start_time"].split(":")[0])
                    start_minute = int(item["start_time"].split(":")[1])
                    end_hour = int(item["end_time"].split(":")[0])
                    end_minute = int(item["end_time"].split(":")[1])
                    start_time = datetime.timedelta(
                        hours=start_hour, minutes=start_minute
                    )
                    end_time = datetime.timedelta(hours=end_hour, minutes=end_minute)
                    interval = datetime.timedelta(minutes=30)

                    existing_slots = final_hours_counts_per_day[weekly_schema[weekday]]

                    while start_time < end_time:
                        new_slot = str(start_time).zfill(8)[:-3]
                        if new_slot not in existing_slots:
                            existing_slots.append(new_slot)
                        start_time += interval

                    final_hours_counts_per_day[weekly_schema[weekday]] = existing_slots
            slots_fixture[str(slot["_id"])] = final_hours_counts_per_day

        # Organize court and slot data into a final fixture dictionary
        final_slots_fixture = {}
        for key, value in court_slots_fixture.items():
            data_list = []
            for slot_id in value:
                if slots_fixture.get(slot_id):
                    data_list.append(slots_fixture[slot_id])
            final_slots_fixture[key] = data_list
        # Return the final fixture dictionary containing bookable slots
        return final_slots_fixture
    except Exception as e:
        utils.raise_exception(e=e)


async def calculate_bookable_hours(
    selected_duration: str,
    fixture_duration: str,
    final_slots_fixture: Dict[str, List[Any]],
):
    """
    Calculate the total number of bookable slots for a specified duration and fixture.

    Args:
        selected_duration (str): The selected duration ("day", "week", or "month").
        fixture_duration (str): The specific duration within the fixture (e.g., "Monday" for week).
        final_slots_fixture (Dict[str, List[str]]): The dictionary containing bookable slots data.

    Returns:
        int: The total number of bookable slots for the specified duration and fixture.
    """

    total_bookable_slots = 0
    if selected_duration == "day":
        # Extract hour and day from the fixture duration
        hour = fixture_duration.split(", ")[0]
        day = fixture_duration.split(", ")[1]

        # Initialize a dictionary to count bookable slots for each hour
        final_hours_slots_fixture: Dict[str, int] = {}

        # Iterate through court slots and count bookable slots for the specified day and hour
        for key, value in final_slots_fixture.items():
            for slot in value:
                slots_of_day = slot[day]
                for slot_time in slots_of_day:
                    if slot_time in list(final_hours_slots_fixture.keys()):
                        previous_value = final_hours_slots_fixture[slot_time]
                        final_hours_slots_fixture[slot_time] = previous_value + 1
                    else:
                        final_hours_slots_fixture[slot_time] = 1

        # Sum the count of bookable slots for the specified hour and half-hour slot
        total_bookable_slots += final_hours_slots_fixture.get(hour, 1)
        total_bookable_slots += final_hours_slots_fixture.get(
            f"{hour.split(':')[0]}:30", 0
        )
    elif selected_duration == "week" or selected_duration == "month":
        # Sum the count of bookable slots for each day in the week or month
        for key, value in final_slots_fixture.items():
            for slot in value:
                total_bookable_slots += len(slot[fixture_duration])
    return total_bookable_slots


async def count_time_slots(
    club_id: str,
    club_courts_ids: List[str],
    club_timezone: pytz.tzinfo.BaseTzInfo,
    start_time: int,
    end_time: int,
    selected_duration: str,
):
    """
    Count bookable time slots for a specified duration and time range in a club.

    Args:
        club_id (str): The ID of the club for which time slots are calculated.
        club_courts_ids (List[str]): List of court IDs for which time slots are calculated.
        club_timezone (datetime.timezone): Timezone of the club.
        start_time (int): Start time of the time range in milliseconds.
        end_time (int): End time of the time range in milliseconds.
        selected_duration (str): The selected duration ("day", "week", "month", or "year").

    Returns:
        Dict[str, float]: A dictionary containing the count of bookable time slots for each interval.
    """

    try:
        # Initialize a fixture dictionary for time slots
        time_slots_fixture = {
            "day": await utils.generate_time_slots_fixture_for_provided_time_with_hours_and_minutes(
                start_time="00:00", end_time="23:31", default_value=None, time_gap=60
            ),
            "week": {
                "Monday": 0,
                "Tuesday": 0,
                "Wednesday": 0,
                "Thursday": 0,
                "Friday": 0,
                "Saturday": 0,
                "Sunday": 0,
            },
            "month": {f"{count:02}": 0 for count in range(1, 32)},
            "year": {
                month: 0
                for month in [
                    "January",
                    "February",
                    "March",
                    "April",
                    "May",
                    "June",
                    "July",
                    "August",
                    "September",
                    "October",
                    "November",
                    "December",
                ]
            },
        }

        # Count bookable slots for the specified club and courts
        final_slots_fixture = await count_bookable_slots(
            club_id=club_id, club_courts_ids=club_courts_ids
        )

        # Initialize the response dictionary based on the selected duration
        response = time_slots_fixture[selected_duration]

        # Convert start and end times to datetime objects
        utc_start_datetime = datetime.datetime.utcfromtimestamp(start_time / 1000)
        utc_end_datetime = datetime.datetime.utcfromtimestamp(end_time / 1000)
        opening_time = utc_start_datetime.replace(tzinfo=pytz.utc).astimezone(
            club_timezone
        )
        closing_time = utc_end_datetime.replace(tzinfo=pytz.utc).astimezone(
            club_timezone
        )

        # Initialize a dictionary to store bookable slots per weekday
        hours_slots_fixture_per_weekday: Dict[str, List[str]] = {
            weekday: [] for weekday in time_slots_fixture["week"].keys()
        }

        # Iterate through the final slots fixture and populate the weekday slots dictionary
        for key, value in final_slots_fixture.items():
            for slot in value:
                for weekday, slots_values in slot.items():
                    for time_slot in slots_values:
                        previous_values = hours_slots_fixture_per_weekday[weekday]
                        previous_values.append(time_slot)
                        hours_slots_fixture_per_weekday[weekday] = previous_values

        # Iterate through time intervals and calculate the total bookable slots
        while opening_time <= closing_time:
            key = await format_time_key(selected_duration, opening_time)
            fixture_duration = opening_time.strftime("%A")

            # For "day" duration, include the specific hour and weekday in the fixture duration
            if selected_duration == "day":
                fixture_duration = (
                    f"{opening_time.time().hour:02}:00, {fixture_duration}"
                )

            # Calculate the total bookable slots for the current interval
            total_bookable_slots = await calculate_bookable_hours(
                selected_duration=selected_duration,
                fixture_duration=fixture_duration,
                final_slots_fixture=final_slots_fixture,
            )

            # For "year" duration, calculate total bookable slots based on weekday slots
            if selected_duration == "year":
                total_bookable_slots = len(
                    hours_slots_fixture_per_weekday[fixture_duration]
                )

            # Update the response dictionary with the total bookable slots for the interval
            if response[key]:
                previous_value = response[key]
                response[key] = previous_value + total_bookable_slots
            else:
                response[key] = total_bookable_slots

            # Increment the opening time based on the selected duration
            opening_time += (
                datetime.timedelta(hours=1)
                if selected_duration == "day"
                else datetime.timedelta(hours=24)
            )
        # Return the final response dictionary containing bookable time slots
        return response
    except Exception as e:
        utils.raise_exception(e=e)


async def format_data_for_selected_duration(
    club_id: str,
    club_courts_ids: List[str],
    club_timezone: pytz.tzinfo.BaseTzInfo,
    start_time: int,
    end_time: int,
    selected_duration: STATISTICS_INPUT_DURATION_TYPES,
    data: Dict[str, Dict[str, int]],
    hottest_time_slots: Dict[str, int] = {},
    total_price: int = 0,
):
    """
    Format data for the selected duration by aggregating statistics into time slots.

    Args:
        club_id (str): The ID of the club for which data is formatted.
        club_courts_ids (List[str]): List of court IDs for which data is formatted.
        club_timezone (pytz.tzinfo.BaseTzInfo): Timezone of the club.
        start_time (int): Start time of the time range in milliseconds.
        end_time (int): End time of the time range in milliseconds.
        selected_duration (STATISTICS_INPUT_DURATION_TYPES): The selected duration.
        data (Dict[str, Dict[str, int]]): The original data containing statistics.
        hottest_time_slots (Dict[str, int]): Dictionary of hottest time slots (optional).
        total_price (int): Total price for the specified duration (optional).

    Returns:
        Dict[str, Dict[str, int]]: Formatted data with aggregated statistics in time slots.
    """

    try:
        # Count bookable time slots for the specified duration
        total_bookable_slots_fixture: Dict[str, float] = await count_time_slots(
            club_id=club_id,
            club_timezone=club_timezone,
            club_courts_ids=club_courts_ids,
            start_time=start_time,
            end_time=end_time,
            selected_duration=selected_duration,
        )

        # Initialize the response dictionary to store formatted data
        response: Dict[str, Dict[str, int]] = {}

        # Define the date format for parsing date strings
        date_format = "%Y-%m-%d %H:%M"

        # Iterate through the original data and aggregate statistics into time slots
        if selected_duration == "day":
            for key, value in data.items():
                # Generate time slots fixture for a day
                day_time_slots_fixture = await utils.generate_time_slots_fixture_for_provided_time_with_hours_and_minutes(
                    start_time="00:00", end_time="23:31", time_gap=60
                )
                for value_key, value_value in value.items():
                    # Extract the hour from the timestamp and update the time slot count
                    time = f"{value_key.split(' ')[1].split(':')[0]}:00"
                    previous_value = day_time_slots_fixture[time]
                    day_time_slots_fixture[time] = previous_value + value_value
                response[key] = day_time_slots_fixture
        elif selected_duration == "week":
            for key, value in data.items():
                # Initialize a time slots fixture for a week
                week_time_slots_fixture = {
                    "Monday": 0,
                    "Tuesday": 0,
                    "Wednesday": 0,
                    "Thursday": 0,
                    "Friday": 0,
                    "Saturday": 0,
                    "Sunday": 0,
                }
                for value_key, value_value in value.items():
                    # Extract the day from the timestamp and update the time slot count
                    day = datetime.datetime.strptime(value_key, date_format).strftime(
                        "%A"
                    )
                    previous_value = week_time_slots_fixture[day]
                    week_time_slots_fixture[day] = previous_value + value_value
                response[key] = week_time_slots_fixture
        elif selected_duration == "month":
            for key, value in data.items():
                # Initialize a time slots fixture for a month
                month_time_slots_fixture = {
                    f"0{count}" if count <= 9 else f"{count}": 0
                    for count in range(1, 32)
                }
                for value_key, value_value in value.items():
                    # Extract the date from the timestamp and update the time slot count
                    date = value_key.split(" ")[0].split("-")[2]
                    previous_value = month_time_slots_fixture[date]
                    month_time_slots_fixture[date] = previous_value + value_value
                response[key] = month_time_slots_fixture

        elif selected_duration == "year":
            for key, value in data.items():
                # Initialize a time slots fixture for a year
                year_time_slots_fixture = {
                    "January": 0,
                    "February": 0,
                    "March": 0,
                    "April": 0,
                    "May": 0,
                    "June": 0,
                    "July": 0,
                    "August": 0,
                    "September": 0,
                    "October": 0,
                    "November": 0,
                    "December": 0,
                }
                for value_key, value_value in value.items():
                    # Extract the month from the timestamp and update the time slot count
                    month = datetime.datetime.strptime(value_key, date_format).strftime(
                        "%B"
                    )
                    previous_value = year_time_slots_fixture[month]
                    year_time_slots_fixture[month] = previous_value + value_value
                response[key] = year_time_slots_fixture

        # Format the response by calling a utility function
        return await format_response(
            response=response,
            total_price=total_price,
            total_bookable_slots_fixture=total_bookable_slots_fixture,
            hottest_time_slots=hottest_time_slots,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def format_response(
    total_bookable_slots_fixture: Dict[str, float],
    response: Dict[str, Dict[str, int]],
    hottest_time_slots: Dict[str, int] = {},
    total_price: int = 0,
):
    """
    Format the response by creating a dictionary with x and y values for visualization.

    Args:
        total_bookable_slots_fixture (Dict[str, float]): Total bookable slots or total price for each x value.
        response (Dict[str, Dict[str, int]]): Original response containing aggregated statistics.
        hottest_time_slots (Dict[str, int]): Dictionary of hottest time slots (optional).
        total_price (int): Total price for the specified duration (optional).

    Returns:
        Dict[str, Dict[str, int]]: Formatted response dictionary with x and y values for visualization.
    """

    formatted_response = {}

    # Iterate through the original response and create a formatted response
    for key, value in response.items():
        data_list = []
        for value_key, value_value in value.items():
            data_dict = {}
            data_dict["x"] = value_key
            # Calculate y value based on the type of statistic (e.g., bookings_count)
            if not total_price and key == "bookings_count":
                bookable_slots = total_bookable_slots_fixture[value_key]
                result = ((value_value / bookable_slots) * 100) if bookable_slots else 0
            else:
                result = value_value
            data_dict["y"] = str(round(result, 1))
            data_list.append(data_dict)
        formatted_response[key] = data_list

    # Add hottest_time_slots to the formatted response if available
    if hottest_time_slots:
        data_list = []
        for key in hottest_time_slots:
            data_dict = {}
            data_dict["x"] = key
            data_dict["y"] = str(hottest_time_slots[key])
            data_list.append(data_dict)
        formatted_response["hottest_time_slots"] = data_list
    return formatted_response


async def get_filtered_activity_type_records(records: list):
    """
    Filter activity records based on different activity types.

    Args:
        records (list): List of activity records to be filtered.

    Returns:
        dict: Dictionary containing filtered records for each activity type.
    """

    try:

        def filter_records(activity_type):
            """
            Helper function to filter records for a specific activity type.

            Args:
                activity_type (str): Activity type to filter.

            Returns:
                list: List of records filtered by the specified activity type.
            """

            return list(
                filter(lambda record: record["activity_type"] == activity_type, records)
            )

        # List of activity types to filter
        activity_types = [
            "Match",
            "Training",
            "Tournament",
            "Book Court",
        ]

        # Create a dictionary with filtered records for each activity type
        return {
            activity_type: filter_records(activity_type)
            for activity_type in activity_types
        }
    except Exception as e:
        utils.raise_exception(e=e)


async def calculate_percentage_change(previous_value: float, current_value: float):
    """
    Calculate the percentage change between two values.

    Args:
        previous_value (float): The previous value.
        current_value (float): The current value.

    Returns:
        float: The calculated percentage change.
    """

    # Check if both values are zero, in which case the percentage change is zero
    if previous_value == 0 and current_value == 0:
        return 0
    # Check if the previous value is zero, avoiding division by zero
    elif previous_value == 0:
        return 0
    # Calculate the percentage change using the formula: ((current - previous) / previous) * 100
    else:
        return round(((current_value - previous_value) / previous_value) * 100, 1)


async def get_counts_per_day(
    time_slots_fixture: Dict[str, int],
    data_list: list,
    start_time: int,
    end_time: int,
    is_bookings: bool = False,
    is_tounaments: bool = False,
    is_trainings: bool = False,
):
    """
    Count the occurrences of events per day and update the time slots fixture.

    Args:
        time_slots_fixture (Dict[str, int]): Fixture containing time slots and their initial counts.
        data_list (list): List of events to be counted.
        start_time (int): Start time of the analysis period.
        end_time (int): End time of the analysis period.

    Returns:
        Tuple[Dict[str, int], Dict[str, int]]: A tuple containing the sorted counts per day and the updated time slots fixture.
    """

    try:
        matches_count_per_day: Dict[str, int] = {}

        # Iterate through the provided list of events
        for item in data_list:
            if item:
                formatted_start_datetime: datetime.datetime = item[
                    "formatted_start_datetime"
                ]
                formatted_end_datetime: datetime.datetime = item[
                    "formatted_end_datetime"
                ]

                # Convert start and end datetimes to string representations
                start_date_strftime = formatted_start_datetime.strftime(
                    "%Y-%m-%d %H:%M"
                )
                end_date_strftime = formatted_end_datetime.strftime("%Y-%m-%d %H:%M")

                # Extract start and end times from the datetime strings
                start_time_str = start_date_strftime.split(" ")[1]
                end_time_str = end_date_strftime.split(" ")[1]

                # Generate a temporary time slots fixture for the event duration
                temp_fixture = await utils.generate_time_slots_fixture_for_provided_time_with_hours_and_minutes(
                    start_time_str, end_time_str, default_value=1
                )

                # Update the counts in the overall time slots fixture
                for key, value in temp_fixture.items():
                    if key not in time_slots_fixture.keys():
                        key = f"{key.split(':')[0]}:00"
                    previous_value = time_slots_fixture.get(key)
                    time_slots_fixture[key] = (
                        previous_value + 1 * len(item["court_ids"])
                        if previous_value
                        else len(item["court_ids"])
                    )

                if is_bookings:
                    # Generate a time slots fixture for the specific booking slots
                    booking_date_time_slots_fixture = await utils.get_dict_of_datetime_with_30_miutes_slots_between_provided_epoch(
                        formatted_start_datetime,
                        formatted_end_datetime - datetime.timedelta(minutes=1),
                    )

                    # Update the counts for matches per day
                    for key, value in booking_date_time_slots_fixture.items():
                        if key in list(matches_count_per_day.keys()):
                            previous_value = matches_count_per_day[key]
                            matches_count_per_day[key] = previous_value + 1 * len(
                                item["court_ids"]
                            )
                        else:
                            matches_count_per_day[key] = 1 * len(item["court_ids"])
                elif is_tounaments or is_trainings:
                    if start_date_strftime in list(matches_count_per_day.keys()):
                        previous_value = matches_count_per_day[start_date_strftime]
                        matches_count_per_day[start_date_strftime] = previous_value + 1
                    else:
                        matches_count_per_day[start_date_strftime] = 1
                else:
                    if start_date_strftime in list(matches_count_per_day.keys()):
                        previous_value = matches_count_per_day[start_date_strftime]
                        matches_count_per_day[
                            start_date_strftime
                        ] = previous_value + 1 * len(item["court_ids"])
                    else:
                        matches_count_per_day[start_date_strftime] = 1 * len(
                            item["court_ids"]
                        )

        # Return the sorted counts per day and the updated time slots fixture
        return dict(sorted(matches_count_per_day.items())), time_slots_fixture
    except Exception as e:
        utils.raise_exception(e=e)


async def format_datetime_by_club_time_zone(
    club_timezone: pytz.tzinfo.BaseTzInfo, data_list: list
):
    """
    Format datetime values in the provided data list to the club's timezone.

    Args:
        club_timezone (datetime.timezone): Timezone of the club.
        data_list (list): List of data containing datetime values to be formatted.

    Returns:
        List[Dict[str, Union[datetime.datetime, Any]]]: A list of dictionaries with formatted datetime values.
    """

    # Iterate through the provided list of data
    for item in data_list:
        if item:
            # Extract UTC start datetime from the item
            utc_start_datetime = datetime.datetime.utcfromtimestamp(
                item["start_datetime"] / 1000
            )

            # Extract UTC end datetime from the item, considering both "end_datetime" and "stop_datetime"
            utc_end_datetime = datetime.datetime.utcfromtimestamp(
                item.get("end_datetime", item.get("stop_datetime")) / 1000
            )

            # Convert UTC start and end datetimes to the club's timezone
            user_timezone_start_datetime = utc_start_datetime.replace(
                tzinfo=pytz.utc
            ).astimezone(club_timezone)
            user_timezone_end_datetime = utc_end_datetime.replace(
                tzinfo=pytz.utc
            ).astimezone(club_timezone)

            # Update the item with the formatted start and end datetimes
            item["formatted_start_datetime"] = user_timezone_start_datetime
            item["formatted_end_datetime"] = user_timezone_end_datetime

    # Return the list of data with formatted datetime values
    return data_list


async def get_bookings(booking_records: list, club_timezone: pytz.tzinfo.BaseTzInfo):
    """
    Retrieve booking details for the given booking records and format datetimes to the club's timezone.

    Args:
        booking_records (list): List of booking records with activity IDs.
        club_timezone (datetime.timezone): Timezone of the club.

    Returns:
        List[Dict[str, Union[datetime.datetime, Any]]]: A list of dictionaries containing booking details with formatted datetimes.
    """

    try:
        # Extract activity IDs from booking records
        bookings_records_activity_ids = [
            record["activity_id"] for record in booking_records
        ]

        # Retrieve bookings from the database based on the extracted activity IDs
        bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                {
                    "_id": {
                        "$in": [
                            ObjectId(activity_id)
                            for activity_id in bookings_records_activity_ids
                        ]
                    }
                }
            )
        )

        # Format booking datetimes to the club's timezone
        return await format_datetime_by_club_time_zone(club_timezone, bookings)
    except Exception as e:
        utils.raise_exception(e=e)


async def get_full_matches_records(full_matches_records: list):
    """
    Filter and retrieve full matches records with exactly 4 players.

    Args:
        full_matches_records (list): List of full matches records.

    Returns:
        List[Dict[str, Union[Any, List[Any]]]]: Filtered list of full matches records.
    """

    try:
        # Filter full matches records with exactly 4 players
        return list(
            filter(lambda record: len(record.get("players")) == 4, full_matches_records)
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_full_matches(
    full_match_records: list, club_timezone: pytz.tzinfo.BaseTzInfo
):
    """
    Retrieve full match records using their activity IDs and format them in the club's timezone.

    Args:
        full_match_records (list): List of full match records.
        club_timezone (datetime.timezone): Timezone of the club.

    Returns:
        List[Dict[str, Union[Any, List[Any]]]]: List of full match records formatted in the club's timezone.
    """

    try:
        # Extract activity IDs from full match records
        matches_records_activity_ids = [
            record["activity_id"] for record in full_match_records
        ]

        # Retrieve full matches records from the database using their activity IDs
        matches = list(
            mongodb_client[DBInfo.database][CollInfo.matches].find(
                {
                    "_id": {
                        "$in": [
                            ObjectId(activity_id)
                            for activity_id in matches_records_activity_ids
                        ]
                    }
                }
            )
        )

        # Return formatted match records in the club's timezone
        return await format_datetime_by_club_time_zone(club_timezone, matches)
    except Exception as e:
        utils.raise_exception(e=e)


async def get_full_trainings_records(
    full_trainings_records: list,
    club_timezone: pytz.tzinfo.BaseTzInfo,
):
    """
    Retrieve and categorize full training records along with relevant training details.

    Args:
        full_trainings_records (list): List of full training records.
        club_timezone (datetime.timezone): Timezone of the club.

    Returns:
        Tuple[
            List[Dict[str, Any]], List[Optional[Dict[str, Any]]],
            List[Dict[str, Any]], List[Optional[Dict[str, Any]]]
        ]: Categorized lists of training records and relevant training details.
    """

    try:
        # Initialize dictionaries to store relevant training details and categorized training records
        relevant_training_details = {}
        trainings_records_data_list = []
        trainings = []
        full_trainings_records_data_list = []
        full_trainings = []

        # Extract activity IDs from full training records
        activity_ids = [record["activity_id"] for record in full_trainings_records]

        # Retrieve training details from the database using activity IDs
        training_details_cursor = list(
            mongodb_client[DBInfo.database][CollInfo.trainings].find(
                {
                    "_id": {
                        "$in": [ObjectId(activity_id) for activity_id in activity_ids]
                    }
                }
            )
        )

        # Format training details in the club's timezone
        training_details_cursor = await format_datetime_by_club_time_zone(
            club_timezone, training_details_cursor
        )

        # Create a dictionary with training details relevant to 'PAY DIRECT' payments
        for details in training_details_cursor:
            if details["payment"] == "PAY DIRECT":
                relevant_training_details[details["_id"]] = details

        # Categorize training records based on player count and relevant training details
        for record in full_trainings_records:
            activity_id = ObjectId(record["activity_id"])
            trainings_records_data_list.append(record)
            trainings.append(relevant_training_details.get(activity_id, None))
            if len(record["players"]) == relevant_training_details.get(
                activity_id, {}
            ).get("no_of_players"):
                full_trainings_records_data_list.append(record)
                full_trainings.append(relevant_training_details.get(activity_id, None))

        # Return categorized lists of training records and relevant training details
        return (
            trainings_records_data_list,
            trainings,
            full_trainings_records_data_list,
            full_trainings,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_full_tournaments_records(
    full_tournaments_records: list,
    club_timezone: pytz.tzinfo.BaseTzInfo,
):
    """
    Retrieve and categorize full tournament records along with relevant tournament details.

    Args:
        full_tournaments_records (list): List of full tournament records.
        club_timezone (datetime.timezone): Timezone of the club.

    Returns:
        Tuple[
            List[Dict[str, Any]], List[Optional[Dict[str, Any]]],
            List[Dict[str, Any]], List[Optional[Dict[str, Any]]]
        ]: Categorized lists of tournament records and relevant tournament details.
    """

    try:
        # Initialize dictionaries to store relevant tournament details and categorized tournament records
        relevant_tournament_details = {}
        tournaments_records_data_list = []
        tournaments = []
        full_tournaments_records_data_list = []
        full_tournaments = []

        # Extract activity IDs from full tournament records
        activity_ids = [record["activity_id"] for record in full_tournaments_records]

        # Retrieve tournament details from the database using activity IDs
        tournament_details_cursor = list(
            mongodb_client[DBInfo.database][CollInfo.tournaments].find(
                {
                    "_id": {
                        "$in": [ObjectId(activity_id) for activity_id in activity_ids]
                    }
                }
            )
        )

        # Format tournament details in the club's timezone
        tournament_details_cursor = await format_datetime_by_club_time_zone(
            club_timezone, tournament_details_cursor
        )

        # Create a dictionary with tournament details relevant to 'PAY DIRECT' payments
        for details in tournament_details_cursor:
            relevant_tournament_details[details["_id"]] = details

        # Categorize tournament records based on player count and relevant tournament details
        for record in full_tournaments_records:
            activity_id = ObjectId(record["activity_id"])
            tournaments_records_data_list.append(record)
            tournaments.append(relevant_tournament_details.get(activity_id, None))
            if len(record["players"]) == relevant_tournament_details.get(
                activity_id, {}
            ).get("no_of_players"):
                full_tournaments_records_data_list.append(record)
                full_tournaments.append(
                    relevant_tournament_details.get(activity_id, None)
                )

        # Return categorized lists of tournament records and relevant tournament details
        return (
            tournaments_records_data_list,
            tournaments,
            full_tournaments_records_data_list,
            full_tournaments,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_bookings_and_matches_total_price(data_list: list):
    """
    Calculate the total price and distribution of prices for bookings or matches per time slot.

    Args:
        data_list (list): List of booking or match records.

    Returns:
        Tuple[Dict[str, float], float]: A tuple containing a dictionary with the distribution
        of prices per time slot and the total price for bookings or matches.
    """

    try:
        # Initialize dictionaries and variables to store matches count per day and total price
        matches_count_per_day: Dict[str, int] = {}
        booking_or_matches_total_price = 0

        # Iterate over each booking or match record in the provided data list
        for item in data_list:
            if item:
                # Extract relevant datetime information and total price from the item
                formatted_start_datetime: datetime.datetime = item[
                    "formatted_start_datetime"
                ]
                formatted_end_datetime: datetime.datetime = item[
                    "formatted_end_datetime"
                ]

                total_price = item.get("total_price", 0)

                # Generate time slots for the booking or match duration
                booking_date_time_slots_fixture = await utils.get_dict_of_datetime_with_30_miutes_slots_between_provided_epoch(
                    formatted_start_datetime,
                    formatted_end_datetime - datetime.timedelta(minutes=1),
                )

                # Calculate the length of time slots fixture
                len_of_booking_date_time_slots_fixture = len(
                    list(booking_date_time_slots_fixture.keys())
                )

                # Update matches count per day and total price based on time slot distribution
                for key, value in booking_date_time_slots_fixture.items():
                    if key in matches_count_per_day.items():
                        previous_value = matches_count_per_day[key]
                        matches_count_per_day[key] = previous_value + (
                            total_price / len_of_booking_date_time_slots_fixture
                        )
                    else:
                        matches_count_per_day[key] = (
                            total_price / len_of_booking_date_time_slots_fixture
                        )
                # Accumulate total price
                booking_or_matches_total_price += total_price

        # Return the matches count per day and total price as a tuple
        return (
            dict(sorted(matches_count_per_day.items())),
            booking_or_matches_total_price,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_trainings_and_tournaments_total_price(data_list: list):
    """
    Calculate the total price and distribution of prices for trainings or tournaments per start datetime.

    Args:
        data_list (list): List of training or tournament records.

    Returns:
        Tuple[Dict[str, float], float]: A tuple containing a dictionary with the distribution
        of prices per start datetime and the total price for trainings or tournaments.
    """

    try:
        # Initialize dictionaries and variables to store matches count per start datetime and total price
        matches_count_per_day: Dict[str, int] = {}
        trainings_or_tournaments_total_price = 0

        # Iterate over each training or tournament record in the provided data list
        for item in data_list:
            if item:
                # Extract relevant datetime information and calculate total price
                start_datetime: datetime.datetime = item["formatted_start_datetime"]
                formatted_start_datetime = start_datetime.strftime("%Y-%m-%d %H:%M")

                activity_record = await get_activity_record_from_activity_id(
                    str(item["_id"])
                )
                activity_record_players = activity_record["players"]

                number_of_paid_players = 0
                if len(activity_record_players):
                    users = await get_player_users_mongo_id_name_photo(
                        activity_record_players
                    )
                    for user in users:
                        user_transaction = await get_transaction_info_by_source_id(
                            str(activity_record["_id"]), user["mongo_id"]
                        )
                        if user_transaction:
                            if user_transaction["status"] in [
                                "PAYMENT_SUCCESS",
                                "PAYMENT_HOLD",
                            ]:
                                number_of_paid_players += 1

                total_price = item.get("payment_per_person", 0) * number_of_paid_players

                # Update matches count per start datetime and accumulate total price
                if formatted_start_datetime in matches_count_per_day:
                    previous_value = matches_count_per_day[formatted_start_datetime]
                    matches_count_per_day[formatted_start_datetime] = (
                        previous_value + total_price
                    )
                else:
                    matches_count_per_day[formatted_start_datetime] = total_price
                trainings_or_tournaments_total_price += total_price

        # Return the matches count per start datetime and total price as a tuple
        return (
            dict(sorted(matches_count_per_day.items())),
            trainings_or_tournaments_total_price,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_previous_period_activities_details(
    previous_activity_type_records: dict,
    club_timezone: pytz.tzinfo.BaseTzInfo,
):
    """
    Retrieve details of previous period activities, including bookings, matches, trainings, and tournaments.

    Args:
        previous_activity_type_records (list): List of records for previous period activities.
        club_timezone (datetime.timezone): Timezone of the club.

    Returns:
        Tuple[float, float, float, float, float]: A tuple containing the total price and individual prices
        for bookings, matches, trainings, and tournaments during the previous period.
    """

    # Extract records for each activity type
    bookings_records = previous_activity_type_records.get("Book Court", [])
    matches_records = previous_activity_type_records.get("Match", [])
    trainings_records = previous_activity_type_records.get("Training", [])
    tournaments_records = previous_activity_type_records.get("Tournament", [])

    # Retrieve bookings and format by club timezone
    bookings = await get_bookings(
        booking_records=bookings_records, club_timezone=club_timezone
    )

    # Retrieve full details for trainings and tournaments
    _, trainings, _, _ = await get_full_trainings_records(
        full_trainings_records=trainings_records, club_timezone=club_timezone
    )
    _, tournaments, _, _ = await get_full_tournaments_records(
        full_tournaments_records=tournaments_records, club_timezone=club_timezone
    )

    # Retrieve full details for matches
    matches = await get_full_matches(
        full_match_records=matches_records, club_timezone=club_timezone
    )

    # Calculate total price for matches, trainings, tournaments, and bookings
    _, matches_total_price = await get_bookings_and_matches_total_price(
        data_list=matches
    )

    _, trainings_total_price = await get_trainings_and_tournaments_total_price(
        data_list=trainings
    )

    _, tournaments_total_price = await get_trainings_and_tournaments_total_price(
        data_list=tournaments
    )

    _, bookings_total_price = await get_bookings_and_matches_total_price(
        data_list=bookings
    )

    # Calculate the overall total price for the previous period
    previous_period_total_price = (
        bookings_total_price
        + matches_total_price
        + trainings_total_price
        + tournaments_total_price
    )

    # Return a tuple containing the total price and individual prices for each activity type
    return (
        previous_period_total_price,
        bookings_total_price,
        matches_total_price,
        trainings_total_price,
        tournaments_total_price,
    )


async def get_online_payment_list_for_club(
    club_id: str,
    start_datetime: int = 0,
    end_datetime: int = 0,
    limit: int = 0,
    skip: int = 0,
):
    query_filter: Dict[str, Any] = {
        "clubId": club_id,
        "status": {"$ne": "PAYMENT_PROCESSING"},
    }
    if start_datetime and end_datetime:
        # Convert milliseconds to datetime objects
        start_date = utils.ms_to_UTC(start_datetime)
        end_date = utils.ms_to_UTC(end_datetime)
        query_filter["createdAt"] = {"$gte": start_date, "$lte": end_date}

    transactions = list(
        mongodb_client[DBInfo.database][CollInfo.transactions]
        .find(query_filter)
        .sort("createdAt", 1)
        .limit(limit)
        .skip(skip)
    )
    for transaction in transactions:
        user_info: Dict[str, Any] = dict()
        # Fetch user details
        user = mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"_id": ObjectId(transaction["userId"])}
        )

        if user:
            user_info = user

        transaction["transaction_id"] = str(transaction["_id"])
        transaction["player_name"] = user_info.get("name", "N/A")
        transaction["player_email"] = user_info.get("email", "N/A")
        transaction["player_phone"] = user_info.get("phone", "N/A")
        transaction["source_type"] = transaction.get("sourceType", "N/A")
        transaction["description"] = transaction.get("description", "N/A")
        transaction[
            "amount"
        ] = f"{transaction['amount']:.2f} {transaction.get('currency', 'N/A')}"
        transaction["status"] = transaction.get("status", "N/A")
        transaction["receiptUrl"] = transaction.get("receiptUrl", "N/A")
        created_time = transaction.get("createdAt")
        if created_time:
            created_time_str = created_time.strftime("%Y-%m-%d %H:%M:%S")
            transaction["createdAt"] = created_time_str

    return transactions


async def get_combined_payment_list_for_club(
    club_id: str,
    start_datetime: int = 0,
    end_datetime: int = 0,
    limit: int = 0,
    skip: int = 0,
):
    query_filter_transactions: Dict[str, Any] = {
        "clubId": club_id,
        "status": {"$ne": "PAYMENT_PROCESSING"},
    }
    query_filter_joins: Dict[str, Any] = {
        "club_id": club_id,
        "removed": {"$ne": True},
        "join_request": "ACCEPTED",
        "payment_status": {"$ne": "PAYMENT_PROCESSING"},
        "payment_info": {"$exists": True},
    }
    if start_datetime and end_datetime:
        # Convert milliseconds to datetime objects
        start_date = utils.ms_to_UTC(start_datetime)
        end_date = utils.ms_to_UTC(end_datetime)
        query_filter_transactions["createdAt"] = {"$gte": start_date, "$lte": end_date}
        query_filter_joins["updatedAt"] = {"$gte": start_date, "$lte": end_date}

    pipeline: List[Dict[str, Any]] = [
        {"$match": query_filter_joins},
        {"$addFields": {"payment_medium": "Offline"}},
        {"$addFields": {"source_type": "$activity"}},
        {"$addFields": {"join_status": "$join_request"}},
        {"$addFields": {"createdAt": "$updatedAt"}},
        {
            "$unionWith": {
                "coll": CollInfo.transactions,
                "pipeline": [
                    {"$match": query_filter_transactions},
                    {"$addFields": {"payment_medium": "Online"}},
                    {"$addFields": {"source_type": "$sourceType"}},
                ],
            }
        },
        {"$sort": {"createdAt": -1}},
    ]
    if skip:
        pipeline.append({"$skip": skip})
    if limit:
        pipeline.append({"$limit": limit})

    combined_docs = list(
        mongodb_client[DBInfo.database][CollInfo.activity_joins].aggregate(pipeline)
    )
    player_ids = [
        join_doc["player_ids"][0]
        if "player_ids" in join_doc
        else ObjectId(join_doc["userId"])
        for join_doc in combined_docs
    ]
    player_infos = mongodb_client[DBInfo.database][CollInfo.users].find(
        {"$or": [{"firebaseUID": {"$in": player_ids}}, {"_id": {"$in": player_ids}}]},
        {
            "_id": {"$toString": "$_id"},
            "firebaseUID": 1,
            "name": 1,
            "email": 1,
            "phone": 1,
        },
    )

    player_info_dict_firebase: Dict[str, Any] = dict()
    player_info_dict_mongo: Dict[str, Any] = dict()
    for player_info in player_infos:
        player_info_dict_firebase[player_info["firebaseUID"]] = player_info
        player_info_dict_mongo[player_info["_id"]] = player_info

    user_info: Dict[str, Any] = dict()

    for doc in combined_docs:
        doc["offline_receipt_url"] = doc.get("offline_receipt_url", "N/A")
        doc["combined_receipt_url"] = doc.get("combined_receipt_url", "N/A")
        if doc["payment_medium"] == "Offline":
            # Player info
            if doc["player_ids"][0] in player_info_dict_firebase:
                user_info = player_info_dict_firebase[doc["player_ids"][0]]
            elif doc["player_ids"][0].startswith("__lock_slot__"):
                user_info = {
                    "firebaseUID": None,
                    "name": doc["player_ids"][0].split("__")[-1],
                    "email": "N/A",
                    "phone": "N/A",
                }
            else:
                user_info = {
                    "firebaseUID": None,
                    "name": "USER NOT FOUND",
                    "email": "N/A",
                    "phone": "N/A",
                }

            # Payment info
            payment_info = doc.get("payment_info", [])

            # Amount
            amount = 0
            if payment_info is not None:
                if len(payment_info) != 0:
                    amount += sum([item.get("amount", 0) for item in payment_info])
            doc["amount"] = f"{amount:.2f}"

            # Payment Status
            doc["status"] = "PAID" if doc.get("fully_paid", False) else "N/A"

            doc["join_status"] = (
                doc.get("join_request")
                if doc.get("join_request") is not None
                else "N/A"
            )
        elif doc["payment_medium"] == "Online":
            # Player info
            if doc["userId"] in player_info_dict_mongo:
                user_info = player_info_dict_mongo[doc["userId"]]
            else:
                user_info = {
                    "firebaseUID": None,
                    "name": "USER NOT FOUND",
                    "email": "N/A",
                    "phone": "N/A",
                }

            # Amount
            doc["amount"] = f"{doc['amount']:.2f}"

            doc["status"] = (
                "Paid"
                if doc.get("status", "N/A") in ["PAYMENT_SUCCESS", "PAYMENT_HOLD"]
                else "N/A"
            )
            doc["receiptUrl"] = doc.get("receiptUrl", "N/A")

        # GENERAL
        doc["doc_id"] = str(doc["_id"])
        doc["currency"] = doc.get("currency", "N/A")
        doc["player_name"] = (
            user_info.get("name") if user_info.get("name") is not None else "N/A"
        )
        doc["player_email"] = (
            user_info.get("email") if user_info.get("email") is not None else "N/A"
        )
        doc["player_phone"] = (
            user_info.get("phone") if user_info.get("phone") is not None else "N/A"
        )
        doc["source_type"] = doc.get("source_type", "N/A")
        doc["description"] = doc.get("description", "N/A")
        doc["join_status"] = doc.get("join_status", "N/A")
        created_time = doc.get("createdAt", "N/A")
        if created_time:
            del doc["createdAt"]
            created_time_str = created_time.strftime("%Y-%m-%d %H:%M:%S")
            doc["createdAt"] = created_time_str

        # print(combined_docs[6], '\n',combined_docs[7], type(doc["createdAt"]))
    return combined_docs


async def get_activity_transaction_history(
    club_id: str,
    start_datetime: int = 0,
    end_datetime: int = 0,
    query_player_id: Optional[str] = None,
    limit: int = 0,
    skip: int = 0,
):
    try:
        query_filter: Dict[str, Any] = {"club_id": club_id}
        if start_datetime and end_datetime:
            query_filter["start_datetime"] = {"$lt": end_datetime}
            query_filter["end_datetime"] = {"$gt": start_datetime}
        if query_player_id:
            query_filter["$or"] = [
                {"players": {"$in": [query_player_id]}},
                {"players": {"$elemMatch": {"$elemMatch": {"$in": [query_player_id]}}}},
            ]
        activity_records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records]
            .find(query_filter)
            .sort("start_datetime", -1)
            .limit(limit)
            .skip(skip)
        )
        for activity_record in activity_records:
            activity_record["total_paid_amount"] = 0
            activity_record_id = str(activity_record.get("_id"))
            activity_record["_id"] = activity_record_id
            activity_type = activity_record.get("activity_type")
            activity = await database.get_activity_info_db(
                activity_record.get("activity_id"), activity_type
            )
            if activity:
                activity_record["title"] = activity.get("title")
                if activity_type in ["Book Court", "Match"]:
                    activity_record["description"] = activity.get("info")
                    activity_record["total_price"] = activity.get("total_price")
                if activity_type in ["Tournament", "Training"]:
                    activity_record["description"] = activity.get("description")
                    activity_record["total_price"] = activity.get("payment_per_person")
                    activity_record["no_of_players"] = activity.get("no_of_players")

            activity_joins = list(
                mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                    {
                        "activity_record_id": str(activity_record.get("_id")),
                        "removed": False,
                    }
                )
            )
            activity_record["activity_joins"] = list()
            for activity_join in activity_joins:
                activity_join["_id"] = str(activity_join.get("_id"))
                find_transaction = (
                    activity_join.get("payment_status")
                    in ["PAYMENT_SUCCESS", "PAYMENT_HOlD", "REFUND_SUCCESS"]
                ) and activity_join.get("join_request") == "ACCEPTED"
                player_ids = activity_join.get("player_ids")
                activity_join["players"] = []
                for player_id in player_ids:
                    if player_id.startswith("__lock_slot__"):
                        activity_join["players"].append(
                            {
                                "_id": player_id,
                                "mongodb_id": "",
                                "name": "Guest",
                                "email": "",
                                "photo_url": "",
                                "phone_number": "",
                                "transaction": None,
                            }
                        )
                        continue
                    player_info = await database.get_player_user_info_db(player_id)
                    if player_info and find_transaction:
                        transaction = mongodb_client[DBInfo.database][
                            CollInfo.transactions
                        ].find_one(
                            {
                                "sourceId": activity_record_id,
                                "userId": str(player_info.get("mongodb_id")),
                                "status": {
                                    "$in": ["PAYMENT_SUCCESS", "REFUND_SUCCESS"]
                                },
                            }
                        )
                        if transaction:
                            player_info["payment"] = "ONLINE"
                            player_info["transaction"] = transaction
                            activity_record["total_paid_amount"] += transaction.get(
                                "amount", 0
                            )
                        else:
                            player_info["payment"] = "OFFLINE"
                            player_info["transaction"] = None
                    if player_info and not find_transaction:
                        player_info["payment"] = "OFFLINE"
                    if player_info:
                        player_info["mongodb_id"] = str(player_info.get("mongodb_id"))
                    activity_join["players"].append(player_info)
                payment_info_list = activity_join.get("payment_info")
                if payment_info_list:
                    for payment_info in payment_info_list:
                        activity_record["total_paid_amount"] += payment_info.get(
                            "amount", 0
                        )
                activity_record["activity_joins"].append(activity_join)

        return activity_records
    except Exception as e:
        utils.raise_exception(e=e)


async def get_online_and_offline_transaction(activity_records_records):
    total_online_payment = 0
    total_offline_payment = 0
    total_offline_payment_info: List[Dict[str, Any]] = []
    offline_payment_dict: Dict[str, float] = {}
    # payment_service
    for activity_records_record in activity_records_records:
        activity_record_id = str(activity_records_record.get("_id"))

        activity_joins = list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {"activity_record_id": activity_record_id, "removed": {"$ne": True}}
            )
        )
        if not activity_joins:
            continue
        for activity_join in activity_joins:
            if activity_join.get("payment_info"):
                payment_infos = activity_join.get("payment_info")
                for payment_info in payment_infos:
                    payment_service_name = payment_info.get("payment_service")
                    payment_amount = payment_info.get("amount")
                    if payment_amount:
                        total_offline_payment += payment_amount
                        if payment_service_name not in offline_payment_dict.keys():
                            offline_payment_dict[payment_service_name] = 0
                        offline_payment_dict[payment_service_name] += payment_amount

            transactions = await database.get_transaction_docs_by_source_id_db(
                activity_record_id
            )
            for transaction in transactions:
                total_online_payment += transaction.get("amount")

    for key, value in offline_payment_dict.items():
        total_offline_payment_info.append({"payment_service": key, "amount": value})

    return total_online_payment, total_offline_payment, total_offline_payment_info


async def get_activity_financial_statistics_of_club(
    club_id: str,
    start_time: int,
    end_time: int,
):
    """
    Count statistics for a specific time range from the database.

    Args:
        club_id (str): The ID of the club for which statistics are calculated.
        start_time (int): The start timestamp of the time range.
        end_time (int): The end timestamp of the time range.
    Returns:
        dict or None: Calculated statistics for the specified time range, or None if an error occurs.
    """

    try:
        previous_period_start_time = start_time + start_time - end_time
        club_info = await database.get_club_full_info_from_db(club_id)
        currency = club_info.get("currency")
        # Retrieve activity records from the database for the specified time range
        records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "club_id": club_id,
                    "start_datetime": {"$gte": previous_period_start_time},
                    "end_datetime": {"$lte": end_time + 1000},
                }
            )
        )

        # Separate records for the previous period and the current period
        previous_period_records = list(
            filter(lambda record: record["start_datetime"] < start_time, records)
        )

        previous_total_online_payment = 0
        previous_total_offline_payment = 0
        previous_total_online_booking_payments = 0
        previous_total_online_tournament_payments = 0
        previous_total_online_training_payments = 0
        previous_total_online_match_payments = 0
        previous_total_online_series_payments = 0
        previous_total_offline_booking_payments = 0
        previous_total_offline_tournament_payments = 0
        previous_total_offline_training_payments = 0
        previous_total_offline_match_payments = 0
        total_online_payment = 0
        total_offline_payment = 0
        total_online_booking_payments = 0
        total_online_tournament_payments = 0
        total_online_training_payments = 0
        total_online_match_payments = 0
        total_online_series_payments = 0
        total_offline_booking_payments = 0
        total_offline_tournament_payments = 0
        total_offline_training_payments = 0
        total_offline_match_payments = 0
        total_offline_payment_info = []
        total_previous_period_subscription_amount = 0
        total_current_subscription_amount = 0
        total_membership_subscription = {}
        follower_filter = {"club_id": club_id, "following": True}
        member_filter = {"club_id": club_id, "membership_id": {"$ne": None}}
        total_followers = await database.get_filtered_follower_count(follower_filter)
        total_member = await database.get_filtered_follower_count(member_filter)
        # Calculate previous period total prices if there are previous period records
        if len(previous_period_records):
            (
                previous_total_online_payment,
                previous_total_offline_payment,
                previous_total_online_booking_payments,
                previous_total_online_tournament_payments,
                previous_total_online_training_payments,
                previous_total_online_match_payments,
                previous_total_online_series_payments,
                previous_total_offline_booking_payments,
                previous_total_offline_tournament_payments,
                previous_total_offline_training_payments,
                previous_total_offline_match_payments,
                _,
            ) = await get_online_and_offline_payment_all_types(previous_period_records)
            total_previous_period_subscription_amount = (
                await internal.get_subscription_total_amount(
                    club_id, previous_period_start_time, start_time
                )
            )
        # Separate records for the current period
        current_period_records = list(
            filter(lambda record: record["start_datetime"] >= start_time, records)
        )

        # Continue processing for the current period if there are current period records
        if len(current_period_records):
            (
                total_online_payment,
                total_offline_payment,
                total_online_booking_payments,
                total_online_tournament_payments,
                total_online_training_payments,
                total_online_match_payments,
                total_online_series_payments,
                total_offline_booking_payments,
                total_offline_tournament_payments,
                total_offline_training_payments,
                total_offline_match_payments,
                total_offline_payment_info,
            ) = await get_online_and_offline_payment_all_types(current_period_records)
        total_current_subscription_amount = (
            await internal.get_subscription_total_amount(club_id, start_time, end_time)
        )
        total_membership_subscription = (
            await internal.get_subscription_amount_by_membership(
                club_id, start_time, end_time
            )
        )
        total_online_payment_diff = await calculate_percentage_change(
            previous_total_online_payment, total_online_payment
        )
        total_offline_payment_diff = await calculate_percentage_change(
            previous_total_offline_payment, total_offline_payment
        )
        total_online_booking_payment_diff = await calculate_percentage_change(
            previous_total_online_booking_payments, total_online_booking_payments
        )
        total_online_tournament_payment_diff = await calculate_percentage_change(
            previous_total_online_tournament_payments, total_online_tournament_payments
        )
        total_online_training_payment_diff = await calculate_percentage_change(
            previous_total_online_training_payments, total_online_training_payments
        )
        total_online_match_payment_diff = await calculate_percentage_change(
            previous_total_online_match_payments, total_online_match_payments
        )
        total_online_series_payment_diff = await calculate_percentage_change(
            previous_total_online_series_payments, total_online_series_payments
        )
        total_offline_booking_payment_diff = await calculate_percentage_change(
            previous_total_offline_booking_payments, total_offline_booking_payments
        )
        total_offline_tournament_payment_diff = await calculate_percentage_change(
            previous_total_offline_tournament_payments,
            total_offline_tournament_payments,
        )
        total_offline_training_payment_diff = await calculate_percentage_change(
            previous_total_offline_training_payments, total_offline_training_payments
        )
        total_offline_match_payment_diff = await calculate_percentage_change(
            previous_total_offline_match_payments, total_offline_match_payments
        )
        total_combined_payments_diff_percentage = await calculate_percentage_change(
            previous_total_online_payment + previous_total_offline_payment,
            total_online_payment + total_offline_payment,
        )
        total_combined_booking_payments_diff_percentage = (
            await calculate_percentage_change(
                previous_total_online_booking_payments
                + previous_total_offline_booking_payments,
                total_online_booking_payments + total_offline_booking_payments,
            )
        )
        total_combined_tournament_payments_diff_percentage = (
            await calculate_percentage_change(
                previous_total_online_tournament_payments
                + previous_total_offline_tournament_payments,
                total_online_tournament_payments + total_offline_tournament_payments,
            )
        )
        total_combined_training_payments_diff_percentage = (
            await calculate_percentage_change(
                previous_total_online_training_payments
                + previous_total_offline_training_payments,
                total_online_training_payments + total_offline_training_payments,
            )
        )
        total_combined_match_payments_diff_percentage = (
            await calculate_percentage_change(
                previous_total_online_match_payments
                + previous_total_offline_match_payments,
                total_online_match_payments + total_offline_match_payments,
            )
        )

        total_subscription_diff_percentage = await calculate_percentage_change(
            total_previous_period_subscription_amount,
            total_current_subscription_amount,
        )
        membership_subscription = []
        for subscription in total_membership_subscription:
            membership_subscription.append(
                {"x": subscription, "y": total_membership_subscription[subscription]}
            )
        # Return a dictionary containing various statistics for non-operational type
        return {
            "total_online_payment": total_online_payment,
            "total_online_payments_diff_percentage": (
                f"{total_online_payment_diff}%" if total_online_payment_diff else "N/A"
            ),
            "total_online_booking_payments": total_online_booking_payments,
            "total_online_booking_payments_diff_percentage": (
                f"{total_online_booking_payment_diff}%"
                if total_online_booking_payment_diff
                else "N/A"
            ),
            "total_online_tournament_payments": total_online_tournament_payments,
            "total_online_tournament_payments_diff_percentage": (
                f"{total_online_tournament_payment_diff}%"
                if total_online_tournament_payment_diff
                else "N/A"
            ),
            "total_online_training_payments": total_online_training_payments,
            "total_online_training_payments_diff_percentage": (
                f"{total_online_training_payment_diff}%"
                if total_online_training_payment_diff
                else "N/A"
            ),
            "total_online_match_payments": total_online_match_payments,
            "total_online_match_payments_diff_percentage": (
                f"{total_online_match_payment_diff}%"
                if total_online_match_payment_diff
                else "N/A"
            ),
            "total_online_series_payment": total_online_series_payments,
            "total_online_series_payment_diff_percentage": (
                f"{total_online_series_payment_diff}%"
                if total_online_series_payment_diff
                else "N/A"
            ),
            "total_offline_payments": total_offline_payment,
            "total_offline_payments_diff_percentage": (
                f"{total_offline_payment_diff}%"
                if total_offline_payment_diff
                else "N/A"
            ),
            "total_offline_booking_payments": total_offline_booking_payments,
            "total_offline_booking_payments_diff_percentage": (
                f"{total_offline_booking_payment_diff}%"
                if total_offline_booking_payment_diff
                else "N/A"
            ),
            "total_offline_tournament_payments": total_offline_tournament_payments,
            "total_offline_tournament_payments_diff_percentage": (
                f"{total_offline_tournament_payment_diff}%"
                if total_offline_tournament_payment_diff
                else "N/A"
            ),
            "total_offline_training_payments": total_offline_training_payments,
            "total_offline_training_payments_diff_percentage": (
                f"{total_offline_training_payment_diff}%"
                if total_offline_training_payment_diff
                else "N/A"
            ),
            "total_offline_match_payments": total_offline_match_payments,
            "total_offline_match_payments_diff_percentage": (
                f"{total_offline_match_payment_diff}%"
                if total_offline_match_payment_diff
                else "N/A"
            ),
            "total_combined_payments": total_online_payment + total_offline_payment,
            "total_combined_payments_diff_percentage": (
                f"{total_combined_payments_diff_percentage}%"
                if total_combined_payments_diff_percentage
                else "N/A"
            ),
            "total_combined_booking_payments": total_online_booking_payments
            + total_offline_booking_payments,
            "total_combined_booking_payments_diff_percentage": (
                f"{total_combined_booking_payments_diff_percentage}%"
                if total_combined_booking_payments_diff_percentage
                else "N/A"
            ),
            "total_combined_tournament_payments": total_online_tournament_payments
            + total_offline_tournament_payments,
            "total_combined_tournament_payments_diff_percentage": (
                f"{total_combined_tournament_payments_diff_percentage}%"
                if total_combined_tournament_payments_diff_percentage
                else "N/A"
            ),
            "total_combined_training_payments": total_online_training_payments
            + total_offline_training_payments,
            "total_combined_training_payments_diff_percentage": (
                f"{total_combined_training_payments_diff_percentage}%"
                if total_combined_training_payments_diff_percentage
                else "N/A"
            ),
            "total_combined_match_payments": total_online_match_payments
            + total_offline_match_payments,
            "total_combined_match_payments_diff_percentage": (
                f"{total_combined_match_payments_diff_percentage}%"
                if total_combined_match_payments_diff_percentage
                else "N/A"
            ),
            "total_offline_payment_info": total_offline_payment_info,
            "total_previous_period_subscription_amount": total_previous_period_subscription_amount,
            "total_current_subscription_amount": total_current_subscription_amount,
            "total_subscription_diff_percentage": (
                f"{total_subscription_diff_percentage}%"
                if total_subscription_diff_percentage
                else "N/A"
            ),
            "membership_subscription": membership_subscription,
            "total_followers": total_followers,
            "total_member": total_member,
            "currency": currency,
        }

    except Exception as e:
        utils.raise_exception(e=e)


async def get_online_and_offline_payment_all_types(activity_records):
    total_online_payment_info_by_activity_type_dict = {
        "MATCH": 0,
        "TOURNAMENT": 0,
        "BOOKING": 0,
        "TRAINING": 0,
        "SERIES": 0,
    }
    total_offline_payment_info_by_activity_type_dict = {
        "Match": 0,
        "Tournament": 0,
        "Book Court": 0,
        "Training": 0,
    }
    total_online_payment = 0
    total_offline_payment = 0
    total_offline_payment_info: List[Dict[str, Any]] = []
    offline_payment_dict: Dict[str, float] = {}
    activity_record_ids = [
        str(activity_record.get("_id")) for activity_record in activity_records
    ]
    activity_joins = list(
        mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
            {
                "activity_record_id": {"$in": activity_record_ids},
                "removed": {"$ne": True},
            }
        )
    )
    offline_payment_type = {"Match", "Tournament", "Book Court", "Training"}
    online_payment_type = {"MATCH", "TOURNAMENT", "BOOKING", "TRAINING", "SERIES"}
    for activity_join in activity_joins:
        activity = activity_join.get("activity")
        if activity_join.get("payment_info"):
            payment_infos = activity_join.get("payment_info")
            for payment_info in payment_infos:
                payment_service_name = payment_info.get("payment_service")
                payment_amount = payment_info.get("amount")
                if payment_amount:
                    total_offline_payment += payment_amount
                    if payment_service_name not in offline_payment_dict.keys():
                        offline_payment_dict[payment_service_name] = 0
                    offline_payment_dict[payment_service_name] += payment_amount
                    if activity in offline_payment_type:
                        total_offline_payment_info_by_activity_type_dict[
                            activity
                        ] += payment_amount

    for key, value in offline_payment_dict.items():
        total_offline_payment_info.append({"payment_service": key, "amount": value})

    transactions = await database.get_transaction_docs_by_source_id_list_db(
        activity_record_ids
    )
    for transaction in transactions:
        activity_type = transaction.get("activity_type")
        if activity_type in online_payment_type:
            total_online_payment_info_by_activity_type_dict[
                activity_type
            ] += transaction.get("amount")
            total_online_payment += transaction.get("amount")

    total_online_booking_payments = total_online_payment_info_by_activity_type_dict[
        "BOOKING"
    ]
    total_online_tournament_payments = total_online_payment_info_by_activity_type_dict[
        "TOURNAMENT"
    ]
    total_online_training_payments = total_online_payment_info_by_activity_type_dict[
        "TRAINING"
    ]
    total_online_match_payments = total_online_payment_info_by_activity_type_dict[
        "MATCH"
    ]
    total_online_series_payments = total_online_payment_info_by_activity_type_dict[
        "SERIES"
    ]
    total_offline_booking_payments = total_offline_payment_info_by_activity_type_dict[
        "Book Court"
    ]
    total_offline_tournament_payments = (
        total_offline_payment_info_by_activity_type_dict["Tournament"]
    )
    total_offline_training_payments = total_offline_payment_info_by_activity_type_dict[
        "Training"
    ]
    total_offline_match_payments = total_offline_payment_info_by_activity_type_dict[
        "Match"
    ]
    return (
        total_online_payment,
        total_offline_payment,
        total_online_booking_payments,
        total_online_tournament_payments,
        total_online_training_payments,
        total_online_match_payments,
        total_online_series_payments,
        total_offline_booking_payments,
        total_offline_tournament_payments,
        total_offline_training_payments,
        total_offline_match_payments,
        total_offline_payment_info,
    )


async def get_total_days_for_each_weekday(start_datetime: int, end_datetime: int):
    """
    Get total days for each week day within start_datetime and end_datetime

    Args:
        start_datetime (int): start date time in milliseconds
        end_datetime (int): end date time in milliseconds
    Returns:
        Dict
    """
    start_date = datetime.datetime.fromtimestamp(start_datetime / 1000)
    end_date = datetime.datetime.fromtimestamp(end_datetime / 1000)
    total_days = (end_date - start_date).days + 1
    every_total_weekday = total_days // 7
    remaining_day = total_days % 7
    total_weekday = {i + 1: every_total_weekday for i in range(7)}
    first_week_day = start_date.weekday()
    for i in range(remaining_day):
        total_weekday[(first_week_day + i + 1) % 7 + 1] += 1
    return total_weekday


async def calculated_operation_statistics_for_club(
    club_id: str, start_datetime: int, end_datetime: int, user_time_zone: str
):
    """
    Get operational statistics for club

    Args:
        club_id (str): club identifier
        start_datetime (int): start date time in milliseconds
        end_datetime (int): end date time in milliseconds
        user_time_zone (str): user time zone str
    Returns:
        List[str, Dict]
    """
    try:
        date_wise_activity_count_online: Dict[str, int] = defaultdict(int)
        date_wise_activity_count_offline: Dict[str, int] = defaultdict(int)
        date_wise_activity_count_combined: Dict[str, int] = defaultdict(int)

        week_day_wise_activity_count_online: Dict[int, int] = defaultdict(int)
        week_day_wise_activity_count_offline: Dict[int, int] = defaultdict(int)
        week_day_wise_activity_count_combined: Dict[int, int] = defaultdict(int)

        date_wise_activity_duration_online: Dict[str, int] = defaultdict(int)
        date_wise_activity_duration_offline: Dict[str, int] = defaultdict(int)
        date_wise_activity_duration_combined: Dict[str, int] = defaultdict(int)

        week_day_wise_activity_duration_online: Dict[int, int] = defaultdict(int)
        week_day_wise_activity_duration_offline: Dict[int, int] = defaultdict(int)
        week_day_wise_activity_duration_combined: Dict[int, int] = defaultdict(int)

        court_wise_activity_count_online: Dict[str, int] = defaultdict(int)
        court_wise_activity_count_offline: Dict[str, int] = defaultdict(int)
        court_wise_activity_count_combined: Dict[str, int] = defaultdict(int)

        court_wise_activity_duration_online: Dict[str, int] = defaultdict(int)
        court_wise_activity_duration_offline: Dict[str, int] = defaultdict(int)
        court_wise_activity_duration_combined: Dict[str, int] = defaultdict(int)

        date_wise_activity_count_online_graph = []
        date_wise_activity_count_offline_graph = []
        date_wise_activity_count_combined_graph = []

        week_day_wise_activity_count_online_graph = []
        week_day_wise_activity_count_offline_graph = []
        week_day_wise_activity_count_combined_graph = []

        date_wise_activity_duration_online_graph = []
        date_wise_activity_duration_offline_graph = []
        date_wise_activity_duration_combined_graph = []

        week_day_wise_activity_duration_online_graph = []
        week_day_wise_activity_duration_offline_graph = []
        week_day_wise_activity_duration_combined_graph = []

        court_wise_activity_count_online_graph = []
        court_wise_activity_count_offline_graph = []
        court_wise_activity_count_combined_graph = []

        court_wise_activity_duration_online_graph = []
        court_wise_activity_duration_offline_graph = []
        court_wise_activity_duration_combined_graph = []

        total_activity_count_online = 0
        total_activity_hours_online = 0

        total_activity_count_offline = 0
        total_activity_hours_offline = 0

        total_activity_count_combined = 0
        total_activity_hours_combined = 0

        total_activity_hours_online_percentage = 0
        total_activity_hours_offline_percentage = 0
        total_activity_hours_combined_percentage = 0

        week_days_int_to_str = {
            1: "Sun",
            2: "Mon",
            3: "Tue",
            4: "Wed",
            5: "Thu",
            6: "Fri",
            7: "Sat",
        }

        try:
            timezone_obj = pytz.timezone(user_time_zone)
        except Exception:
            timezone_obj = pytz.timezone("UTC")

        activity_records = await internal.get_activity_records_for_statistics(
            club_id, start_datetime, end_datetime
        )
        weekday_wise_booking_hours = await internal.get_week_day_wise_booking_hours(
            club_id, start_datetime, end_datetime
        )
        available_courts = await internal.get_all_available_court_for_price_list(
            club_id, start_datetime, end_datetime
        )
        available_courts_object_ids = [
            ObjectId(court_id) for court_id in available_courts
        ]
        court_infos = await database.get_name_of_court_ids(available_courts_object_ids)
        court_info_map = {
            court_info["court_id"]: court_info["name"] for court_info in court_infos
        }
        per_day_week_day_number = {}
        total_court = len(available_courts)
        for activity_record in activity_records:
            date = activity_record["_id"]["date"]
            court_id = activity_record["_id"]["court_ids"]
            activity_status = activity_record["_id"]["activity_status"]
            weekday = activity_record["start_dayOfWeek"]
            total_activity = activity_record["total_activities"]
            total_duration = activity_record["total_duration"]
            per_day_week_day_number[date] = weekday

            if activity_status == "online":
                date_wise_activity_count_online[date] += total_activity
                week_day_wise_activity_count_online[weekday] += total_activity
                court_wise_activity_count_online[court_id] += total_activity
                date_wise_activity_duration_online[date] += total_duration
                week_day_wise_activity_duration_online[weekday] += total_duration
                court_wise_activity_duration_online[court_id] += total_duration
                total_activity_count_online += total_activity
                total_activity_hours_online += total_duration

            if activity_status == "offline":
                date_wise_activity_count_offline[date] += total_activity
                week_day_wise_activity_count_offline[weekday] += total_activity
                court_wise_activity_count_offline[court_id] += total_activity
                date_wise_activity_duration_offline[date] += total_duration
                week_day_wise_activity_duration_offline[weekday] += total_duration
                court_wise_activity_duration_offline[court_id] += total_duration
                total_activity_count_offline += total_activity
                total_activity_hours_offline += total_duration

            date_wise_activity_count_combined[date] += total_activity
            week_day_wise_activity_count_combined[weekday] += total_activity
            court_wise_activity_count_combined[court_id] += total_activity
            date_wise_activity_duration_combined[date] += total_duration
            week_day_wise_activity_duration_combined[weekday] += total_duration
            court_wise_activity_duration_combined[court_id] += total_duration
            total_activity_count_combined += total_activity
            total_activity_hours_combined += total_duration

        total_days_week_days = await get_total_days_for_each_weekday(
            start_datetime, end_datetime
        )
        total_hours_total_week_day = {
            k: v * total_days_week_days.get(k, 0) * total_court
            for k, v in weekday_wise_booking_hours.items()
        }
        total_hours_each_week_day = {
            k: v * total_court for k, v in weekday_wise_booking_hours.items()
        }

        start_date = datetime.datetime.fromtimestamp(
            start_datetime / 1000, timezone_obj
        )
        end_date = datetime.datetime.fromtimestamp(end_datetime / 1000, timezone_obj)
        current_date = start_date
        while current_date <= end_date:
            per_date = current_date.strftime("%Y-%m-%d")
            current_date += datetime.timedelta(days=1)
            week_day_int = (current_date.weekday() % 7) + 1
            total_hours_day = total_hours_each_week_day.get(week_day_int, 0)
            date_wise_activity_count_online_graph.append(
                {"x": per_date, "y": date_wise_activity_count_online[per_date]}
            )
            date_wise_activity_count_offline_graph.append(
                {"x": per_date, "y": date_wise_activity_count_offline[per_date]}
            )
            date_wise_activity_count_combined_graph.append(
                {"x": per_date, "y": date_wise_activity_count_combined[per_date]}
            )
            if total_hours_day > 0:
                print("total_hours_", total_hours_day)
                print("x", per_date)
                print("y", date_wise_activity_duration_offline[per_date])
                print(
                    "y",
                    round(
                        (
                            date_wise_activity_duration_offline[per_date]
                            / total_hours_day
                        )
                        * 100,
                        2,
                    ),
                )
                date_wise_activity_duration_online_graph.append(
                    {
                        "x": per_date,
                        "y": round(
                            (
                                date_wise_activity_duration_online[per_date]
                                / total_hours_day
                            )
                            * 100,
                            2,
                        ),
                    }
                )
                date_wise_activity_duration_offline_graph.append(
                    {
                        "x": per_date,
                        "y": round(
                            (
                                date_wise_activity_duration_offline[per_date]
                                / total_hours_day
                            )
                            * 100,
                            2,
                        ),
                    }
                )
                date_wise_activity_duration_combined_graph.append(
                    {
                        "x": per_date,
                        "y": round(
                            (
                                date_wise_activity_duration_combined[per_date]
                                / total_hours_day
                            )
                            * 100,
                            2,
                        ),
                    }
                )
            else:
                date_wise_activity_duration_online_graph.append(
                    {
                        "x": per_date,
                        "y": 0,
                    }
                )
                date_wise_activity_duration_offline_graph.append(
                    {
                        "x": per_date,
                        "y": 0,
                    }
                )
                date_wise_activity_duration_combined_graph.append(
                    {"x": per_date, "y": 0}
                )

        for per_week in range(1, 8, 1):
            total_hours = total_hours_total_week_day.get(per_week, 0)
            week_str = week_days_int_to_str[per_week]
            week_day_wise_activity_count_online_graph.append(
                {
                    "x": week_str,
                    "y": week_day_wise_activity_count_online.get(per_week, 0),
                }
            )
            week_day_wise_activity_count_offline_graph.append(
                {
                    "x": week_str,
                    "y": week_day_wise_activity_count_offline.get(per_week, 0),
                }
            )
            week_day_wise_activity_count_combined_graph.append(
                {
                    "x": week_str,
                    "y": week_day_wise_activity_count_combined.get(per_week, 0),
                }
            )
            if total_hours > 0:
                week_day_wise_activity_duration_online_graph.append(
                    {
                        "x": week_str,
                        "y": round(
                            (
                                week_day_wise_activity_duration_online.get(per_week, 0)
                                / total_hours
                            )
                            * 100,
                            2,
                        ),
                    }
                )
                week_day_wise_activity_duration_offline_graph.append(
                    {
                        "x": week_str,
                        "y": round(
                            (
                                week_day_wise_activity_duration_offline.get(per_week, 0)
                                / total_hours
                            )
                            * 100,
                            2,
                        ),
                    }
                )
                week_day_wise_activity_duration_combined_graph.append(
                    {
                        "x": week_str,
                        "y": round(
                            (
                                week_day_wise_activity_duration_combined.get(
                                    per_week, 0
                                )
                                / total_hours
                            )
                            * 100,
                            2,
                        ),
                    }
                )
            else:
                week_day_wise_activity_duration_online_graph.append(
                    {"x": week_str, "y": 0}
                )
                week_day_wise_activity_duration_offline_graph.append(
                    {
                        "x": week_str,
                        "y": 0,
                    }
                )
                week_day_wise_activity_duration_combined_graph.append(
                    {
                        "x": week_str,
                        "y": 0,
                    }
                )

        total_hours_all_day = sum(total_hours_total_week_day.values())
        per_court_total_hours = (
            total_hours_all_day / total_court if total_court > 0 else 0
        )
        for court in available_courts:
            count_name = court_info_map[court]
            court_wise_activity_count_online_graph.append(
                {"x": count_name, "y": court_wise_activity_count_online.get(court, 0)}
            )
            court_wise_activity_count_offline_graph.append(
                {"x": count_name, "y": court_wise_activity_count_offline.get(court, 0)}
            )
            court_wise_activity_count_combined_graph.append(
                {"x": count_name, "y": court_wise_activity_count_combined.get(court, 0)}
            )
            if per_court_total_hours > 0:
                court_wise_activity_duration_online_graph.append(
                    {
                        "x": count_name,
                        "y": round(
                            (
                                court_wise_activity_duration_online.get(court, 0)
                                / per_court_total_hours
                            )
                            * 100,
                            2,
                        ),
                    }
                )
                court_wise_activity_duration_offline_graph.append(
                    {
                        "x": count_name,
                        "y": round(
                            (
                                court_wise_activity_duration_offline.get(court, 0)
                                / per_court_total_hours
                            )
                            * 100,
                            2,
                        ),
                    }
                )
                court_wise_activity_duration_combined_graph.append(
                    {
                        "x": count_name,
                        "y": round(
                            (
                                court_wise_activity_duration_combined.get(court, 0)
                                / per_court_total_hours
                            )
                            * 100,
                            2,
                        ),
                    }
                )
            else:
                court_wise_activity_duration_online_graph.append(
                    {
                        "x": count_name,
                        "y": 0,
                    }
                )
                court_wise_activity_duration_offline_graph.append(
                    {
                        "x": count_name,
                        "y": 0,
                    }
                )
                court_wise_activity_duration_combined_graph.append(
                    {
                        "x": count_name,
                        "y": 0,
                    }
                )

        if total_hours_all_day > 0:
            total_activity_hours_online_percentage = round(
                total_activity_hours_online / total_hours_all_day * 100, 2
            )
            total_activity_hours_offline_percentage = round(
                total_activity_hours_offline / total_hours_all_day * 100, 2
            )
            total_activity_hours_combined_percentage = round(
                total_activity_hours_combined / total_hours_all_day * 100, 2
            )
        return {
            "date_wise_activity_count_online_graph": date_wise_activity_count_online_graph,
            "date_wise_activity_count_offline_graph": date_wise_activity_count_offline_graph,
            "date_wise_activity_count_combined_graph": date_wise_activity_count_combined_graph,
            "week_day_wise_activity_count_online_graph": week_day_wise_activity_count_online_graph,
            "week_day_wise_activity_count_offline_graph": week_day_wise_activity_count_offline_graph,
            "week_day_wise_activity_count_combined_graph": week_day_wise_activity_count_combined_graph,
            "date_wise_activity_duration_online_graph": date_wise_activity_duration_online_graph,
            "date_wise_activity_duration_offline_graph": date_wise_activity_duration_offline_graph,
            "date_wise_activity_duration_combined_graph": date_wise_activity_duration_combined_graph,
            "week_day_wise_activity_duration_online_graph": week_day_wise_activity_duration_online_graph,
            "week_day_wise_activity_duration_offline_graph": week_day_wise_activity_duration_offline_graph,
            "week_day_wise_activity_duration_combined_graph": week_day_wise_activity_duration_combined_graph,
            "court_wise_activity_count_online_graph": court_wise_activity_count_online_graph,
            "court_wise_activity_count_offline_graph": court_wise_activity_count_offline_graph,
            "court_wise_activity_count_combined_graph": court_wise_activity_count_combined_graph,
            "court_wise_activity_duration_online_graph": court_wise_activity_duration_online_graph,
            "court_wise_activity_duration_offline_graph": court_wise_activity_duration_offline_graph,
            "court_wise_activity_duration_combined_graph": court_wise_activity_duration_combined_graph,
            "total_activity_count_online": total_activity_count_online,
            "total_activity_hours_online": round(total_activity_hours_online / 60, 2),
            "total_activity_count_offline": total_activity_count_offline,
            "total_activity_hours_offline": round(total_activity_hours_offline / 60, 2),
            "total_activity_count_combined": total_activity_count_combined,
            "total_activity_hours_combined": round(
                total_activity_hours_combined / 60, 2
            ),
            "total_activity_hours_online_percentage": total_activity_hours_online_percentage,
            "total_activity_hours_offline_percentage": total_activity_hours_offline_percentage,
            "total_activity_hours_combined_percentage": total_activity_hours_combined_percentage,
        }

    except Exception as e:
        print("exception", e)
        return {
            "date_wise_activity_count_online_graph": [],
            "date_wise_activity_count_offline_graph": [],
            "date_wise_activity_count_combined_graph": [],
            "week_day_wise_activity_count_online_graph": [],
            "week_day_wise_activity_count_offline_graph": [],
            "week_day_wise_activity_count_combined_graph": [],
            "date_wise_activity_duration_online_graph": [],
            "date_wise_activity_duration_offline_graph": [],
            "date_wise_activity_duration_combined_graph": [],
            "week_day_wise_activity_duration_online_graph": [],
            "week_day_wise_activity_duration_offline_graph": [],
            "week_day_wise_activity_duration_combined_graph": [],
            "court_wise_activity_count_online_graph": [],
            "court_wise_activity_count_offline_graph": [],
            "court_wise_activity_count_combined_graph": [],
            "court_wise_activity_duration_online_graph": [],
            "court_wise_activity_duration_offline_graph": [],
            "court_wise_activity_duration_combined_graph": [],
            "total_activity_count_online": 0,
            "total_activity_hours_online": 0,
            "total_activity_count_offline": 0,
            "total_activity_hours_offline": 0,
            "total_activity_count_combined": 0,
            "total_activity_hours_combined": 0,
            "total_activity_hours_online_percentage": 0,
            "total_activity_hours_offline_percentage": 0,
            "total_activity_hours_combined_percentage": 0,
        }
