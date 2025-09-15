import datetime
import hashlib
import hmac
import re
import time
from collections import Counter
from enum import Enum
from typing import Dict, List, Optional, Tuple, Union

import geopy.distance
import pytz
from fastapi import HTTPException, status
from intervaltree import Interval, IntervalTree

import database
from configs import config_loader
from log import logger

WEEKDAYS = ["SA", "SU", "MO", "TU", "WE", "TH", "FR"]


# Define the Weekday enum
class Weekday(Enum):
    MON = "mon"
    TUE = "tue"
    WED = "wed"
    THU = "thu"
    FRI = "fri"
    SAT = "sat"
    SUN = "sun"


async def user_auth(club_id, user):
    """
    Verifies user
    """

    if user[1].get("user_type") is None:
        raise_exception(message="User Type could NOT be verified!")

    elif user[1]["user_type"] == "STAFF":
        if user[1]["club_id"] != club_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have the permission!",
            )

    elif user[1]["user_type"] in ["CLUB", "PLAYER"]:
        if user[0] != club_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have the permission!",
            )


def raise_exception(
    status_code: int = status.HTTP_400_BAD_REQUEST,
    e: Optional[Exception] = None,
    message: Optional[str] = None,
    headers: Optional[dict] = None,
    path: str = "Check Logs",
) -> None:
    """Raise HTTPException with error message and path to file.

    Args:
        status_code (int, optional): HTTP status code. Defaults to status.HTTP_400_BAD_REQUEST.
        e (Optional[Exception], optional): Exception. Defaults to None.
        message (Optional[str], optional): Error message. Defaults to None.
        headers (Optional[dict], optional): Headers. Defaults to None.

    Raises:
        HTTPException: HTTPException with error message and path to file
    """

    log_details = {
        "message": str(e) if message is None else message,
        "path": (
            path
            if e is None or e.__traceback__ is None
            else e.__traceback__.tb_frame.f_code.co_filename
            + ":"
            + str(e.__traceback__.tb_lineno)
        ),
    }

    logger.error(
        "Exception Occurred: \n"
        + f"{log_details}"
        + "\n"
        + "-" * 50
        + "ENDED with ERRORS"
        + "-" * 50
    )

    raise HTTPException(
        status_code=status_code,
        detail=log_details,
        headers=headers,
    ) from e


def raise_non_http_exception(
    e: Optional[Exception] = None,
    message: Optional[str] = None,
    path: str = "Check Logs",
) -> None:
    """Raise non-HTTPException with error message and path to file.

    Args:
        e (Optional[Exception], optional): Exception. Defaults to None.
        message (Optional[str], optional): Error message. Defaults to None.

    Raises:
        Exception: Exception with error message and path to file
    """

    log_details = {
        "message": str(e) if message is None else message,
        "path": (
            path
            if e is None or e.__traceback__ is None
            else e.__traceback__.tb_frame.f_code.co_filename
            + ":"
            + str(e.__traceback__.tb_lineno)
        ),
    }

    logger.error(
        "Exception Occurred: \n"
        + f"{log_details}"
        + "\n"
        + "-" * 50
        + "ENDED with ERRORS"
        + "-" * 50
    )


async def make_rule(recurrent, start_datetime):
    """Make a rule to generate timestamps in YYYY-MM-DD HH:MM:SS format.

    Args:
        recurrent: Dictionary containing status, repeat_days, repeat_every, start_datetime, end_datetime

    Returns:
        rule (str): sule that rrulestr() can use to generate datetimes.
    """

    try:
        if not recurrent.status:
            return None

        start_datetime = await milliseconds_to_UTC(start_datetime)
        end_datetime = await milliseconds_to_UTC(recurrent.end_datetime)

        days_bool = list(recurrent.repeat_days.dict().values())
        days = ",".join([WEEKDAYS[i] for i, x in enumerate(days_bool) if x])

        until = end_datetime.replace(":", "").replace("-", "").replace(" ", "")
        start_time = start_datetime.replace(":", "").replace("-", "").replace(" ", "")

        return f"""
        DTSTART:{start_time}
        RRULE:FREQ=WEEKLY;INTERVAL={recurrent.repeat_every};UNTIL={until};BYWEEKDAY={days}
        """

    except Exception as e:
        raise_exception(e=e)


async def milliseconds_to_UTC(ms: int) -> str:
    """
    Converts milliseconds to UTC time
    Args:
        ms: time in milliseconds
    Returns:
        string of time in YYYY-MM-DD hh:mm:ss
    """
    return str(datetime.datetime.fromtimestamp(ms / 1000.0, tz=datetime.timezone.utc))[
        :-6
    ]


async def UTC_to_milliseconds(utc: str):
    """
    Converts UTC to milliseconds time
    Args:
        utc: string of time in YYYY-MM-DD hh:mm:ss
    Returns:
        time in milliseconds
    """
    time = datetime.datetime.strptime(utc, "%Y-%m-%d %H:%M:%S")
    return round(int(time.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000))


async def current_utc_timestamp_in_milliseconds() -> int:
    """Get current UTC timestamp in milliseconds.

    Returns:
        timestamp (int): Current UTC timestamp in milliseconds.
    """

    return int(time.time() * 1e3)


def UTC_to_ms(given_time: datetime.datetime):
    return int(given_time.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)


def ms_to_UTC(ms: int) -> datetime.datetime:
    return datetime.datetime.fromtimestamp(ms / 1000.0, tz=datetime.timezone.utc)


def convert_utc_ms_to_timezone_datetime(utc_timestamp_ms, timezone):
    """
    Converts a UTC epoch timestamp (in milliseconds) to the specified timezone and returns the datetime object in that timezone.

    Args:
        utc_timestamp_ms (int): The epoch timestamp in UTC (in milliseconds).
        timezone (str): The timezone to convert the timestamp to.

    Returns:
        datetime.datetime: The converted datetime object in the specified timezone.
    """
    # Convert UTC timestamp to datetime object
    utc_datetime = datetime.datetime.utcfromtimestamp(utc_timestamp_ms / 1000.0)

    # Create UTC timezone object
    utc_timezone = pytz.timezone("UTC")

    # Convert UTC datetime to timezone-aware datetime
    utc_aware_datetime = utc_timezone.localize(utc_datetime)

    # Create target timezone object
    target_timezone = pytz.timezone(timezone)

    # Convert the timezone-aware datetime to the target timezone and return it
    return utc_aware_datetime.astimezone(target_timezone)


def convert_utc_ms_to_timezone_ms(utc_timestamp_ms, timezone):
    """
    Converts a UTC epoch timestamp (in milliseconds) to the specified timezone and returns the epoch timestamp in milliseconds in that timezone.

    Args:
        utc_timestamp_ms (int): The epoch timestamp in UTC (in milliseconds).
        timezone (str): The timezone to convert the timestamp to.

    Returns:
        int: The converted epoch timestamp in milliseconds in the specified timezone.
    """

    # Convert UTC timestamp to datetime object
    utc_datetime = datetime.datetime.utcfromtimestamp(utc_timestamp_ms / 1000.0)

    # Create UTC timezone object
    utc_timezone = pytz.timezone("UTC")

    # Convert UTC datetime to timezone-aware datetime
    utc_aware_datetime = utc_timezone.localize(utc_datetime)

    # Create target timezone object
    target_timezone = pytz.timezone(timezone)

    # Convert the timezone-aware datetime to the target timezone
    target_datetime = utc_aware_datetime.astimezone(target_timezone)

    # Convert the target datetime to epoch timestamp in the target timezone
    return int(target_datetime.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)


def convert_timezone_datetime_to_utc_datetime(dt: datetime.datetime):
    """
    Converts a local timezone datetime object to the utc timezone datetime object.

    Args:
        dt (datetime.datetime): The datetime object to convert.

    Returns:
        datetime.datetime: The converted datetime object in the utc timezone.
    """
    # Create timezone object for the target timezone
    target_tz = pytz.timezone("UTC")

    return dt.astimezone(target_tz)


def get_current_datetime_in_utc() -> datetime.datetime:
    return datetime.datetime.now(datetime.timezone.utc)


async def find_overlapping_intervals(intervals: List[Tuple[str, str]]):
    # sourcery skip: remove-duplicate-set-key
    """Check if there are overlapping slot intervals for a day
    Args:
        intervals (List[Tuple[str, str]]): List of tuples of start and end time of bookings/slots

    Returns:
        A list of overlapping intervals where each interval is a tuple
    """

    try:
        overlaps = []
        interval_tree = IntervalTree()

        # Add intervals to the tree
        for item in intervals:
            interval = Interval(item[0], item[1])
            if interval not in interval_tree:
                interval_tree.add(interval)
            else:
                # Full overlap
                overlaps.append({interval, interval})

        # Check for overlaps and store them in a list
        for interval in interval_tree:
            overlapping_intervals = interval_tree.overlap(interval)
            if len(overlapping_intervals) > 1 and overlapping_intervals not in overlaps:
                overlaps.append(overlapping_intervals)

        # print(f"Overlaps: {overlaps}")

        return overlaps

    except Exception as e:
        raise_exception(e=e)


async def chop_overlapping_intervals(
    selected_intervals_in_ms: List[Tuple[int, int]],
    intervals_to_chop_in_ms: List[Tuple[int, int]],
):
    """Chop overlapping intervals from selected intervals

    Args:
        selected_intervals_in_ms (List[Tuple[int, int]]): List of slots that are selected by the user for booking
        intervals_to_chop_in_ms (List[Tuple[int, int]]): List of slots that are booked by other users which needs to be chopped from the selected intervals if they overlap

    Returns:
        List[Tuple[int, int]]: List of slots that are selected by the user for booking after chopping the booked intervals
    """

    # create an interval tree from the selected_intervals
    tree = IntervalTree.from_tuples(selected_intervals_in_ms)

    # chop the intervals that are booked
    for booked_interval in intervals_to_chop_in_ms:
        tree.chop(booked_interval[0], booked_interval[1])

    # sort the intervals to convert them to a list of Interval Objects
    tree = sorted(tree)

    # map the intervals to a list of tuples in order to convert them from Interval Objects(x) to tuples
    return list(map(lambda x: (x.begin, x.end), tree))


async def slot_interval_to_ms(
    given_time: datetime.datetime, intervals: List[Tuple[str, str]]
):
    """Convert the slot interval to milliseconds

    Args:
        given_time (datetime): given time
        intervals (List[Dict]): list of intervals

    Returns:
        List[Tuple[int, int]]: list of intervals in milliseconds
    """
    try:
        all_intervals_in_ms = []
        for interval in intervals:
            start_hour, start_minute = interval[0].split(":")
            end_hour, end_minute = interval[1].split(":")

            start_time = given_time.replace(
                hour=int(start_hour), minute=int(start_minute)
            )
            start_time = UTC_to_ms(start_time)

            if end_hour < start_hour or (
                end_hour == start_hour and end_minute <= start_minute
            ):
                # if the end time is before the start time, then it is the next day
                given_time = given_time + datetime.timedelta(days=1)

            end_time = given_time.replace(hour=int(end_hour), minute=int(end_minute))
            end_time = UTC_to_ms(end_time)

            all_intervals_in_ms.append((start_time, end_time))

        return all_intervals_in_ms

    except Exception as e:
        raise_exception(e=e)


async def is_current_time_within_a_slot_interval(
    current_time: datetime.datetime, intervals: List[dict]
):
    """Checks if current time is within a slot interval or not

    Args:
        "current_time": Current time in UTC timezone
        "intervals": List of slot intervals for a day

    Returns:
        bool: True if current time is within a slot interval, False otherwise
    """

    try:
        for interval in intervals:
            start_hour, start_minute = interval["start_time"].split(":")
            end_hour, end_minute = interval["end_time"].split(":")

            start_time = current_time.replace(
                hour=int(start_hour), minute=int(start_minute)
            )

            if end_hour < start_hour or (
                end_hour == start_hour and end_minute <= start_minute
            ):
                # if the end time is before the start time, then it is the next day
                current_time = current_time + datetime.timedelta(days=1)

            end_time = current_time.replace(hour=int(end_hour), minute=int(end_minute))

            if start_time < current_time < end_time:
                return True

        return False

    except Exception as e:
        raise_exception(e=e)


async def distance_between_two_coordinates(
    player_latitude: float,
    player_longitude: float,
    club_latitude: float,
    club_longitude: float,
):
    """Calculate distance between two coordinates.

    Args:
        player_latitude (float): Player latitude.
        player_longitude (float): Player longitude.
        club_latitude (float): Club latitude.
        club_longitude (float): Club longitude.

    Returns:
        float: Distance in km.
    """

    try:
        return geopy.distance.geodesic(
            (player_latitude, player_longitude), (club_latitude, club_longitude)
        ).km

    except Exception as e:
        raise_exception(
            e=e, message="Error calculating distance between two coordinates"
        )


async def ms_to_day_of_the_week(ms: int):
    """
    Takes in time as ms and returs what day of the week it is.

    Args:
        ms: int

    Returns:
        str
    """
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime(
        "%A"
    )


async def get_overlap_mins(start_time: int, end_time: int, time_list: List[int]):
    """
    Returns in mins the amount of overlap.

    Args:
        start_time: int
        end_time: int
        time_list: List[int]

    Returns:
        int
    """

    tree = IntervalTree()
    query_interval = Interval(start_time, end_time)
    counter = Counter(time_list)
    unique_list = [x for x in time_list if counter[x] == 1]
    for i in range(0, len(unique_list), 2):
        tree.add(Interval(unique_list[i], unique_list[i + 1]))

    overlaps = tree.overlap(query_interval)
    overlap_mins = 0
    for interval in overlaps:
        overlap_start = max(interval.begin, query_interval.begin)
        overlap_end = min(interval.end, query_interval.end)
        overlap_length = max(0, overlap_end - overlap_start)
        overlap_mins += overlap_length
    return overlap_mins


async def create_expiration_date_for_training_tournament(
    start_datetime: int, auto_cancel_time: Optional[int], min_no_player: Optional[int]
):
    """Returns a datetime object that indicates an expiration date.

    Args:
        start_datetime: int
        auto_cancel_time: int or None

    Returns:
        datetime object or None
    """

    if auto_cancel_time is None or min_no_player == 0:
        return None

    auto_cancel = await milliseconds_to_UTC(start_datetime - auto_cancel_time)
    auto_cancel = "T".join(auto_cancel.split(" "))

    return datetime.datetime.strptime(auto_cancel, "%Y-%m-%dT%H:%M:%S")


def find_weekday_time_occurrences(
    weekdays: list,
    target_start_time: str,
    target_end_time: str,
    start_date,
    end_date,
    timezone_name="UTC",
):
    """Find utc miliseconds times for booking court for league between sesaon start date and end date"

    Args:
        weekdays: list of weekday. example ["Wed", "Thu"]
        target_start_time: start time of weekdays for booking court
        target_end_time: end time of weekdays for booking court
        start_date: season start date
        end_date: season end date
        timezone_name: timezone
    Returns:
        list of tuple of occurrence time
    """
    target_start_hour, target_start_minute = map(int, target_start_time.split(":"))
    target_end_hour, target_end_minute = map(int, target_end_time.split(":"))

    repeated_days = {
        "mon": False,
        "tue": False,
        "wed": False,
        "thu": False,
        "fri": False,
        "sat": False,
        "sun": False,
    }
    for day in weekdays:
        if hasattr(Weekday, day.upper()):
            repeated_days[day.lower()] = True
    formatted_start_date = datetime.datetime.strptime(start_date, "%Y-%m-%d")
    occurrence_start_time = formatted_start_date + datetime.timedelta(
        hours=target_start_hour, minutes=target_start_minute
    )
    start_milliseconds = int(
        occurrence_start_time.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000
    )

    occurrence_end_time = formatted_start_date + datetime.timedelta(
        hours=target_end_hour, minutes=target_end_minute
    )
    end_milliseconds = int(
        occurrence_end_time.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000
    )

    formatted_end_date = datetime.datetime.strptime(end_date, "%Y-%m-%d")

    timezone = pytz.timezone(timezone_name)

    # Localize the input datetime to the specified timezone
    input_datetime = timezone.localize(formatted_end_date)

    # Calculate the date and time 23 hours, 59 minutes, and 59 seconds later
    future_datetime = input_datetime + datetime.timedelta(
        hours=23, minutes=59, seconds=59
    )

    # Convert the future datetime to UTC time
    season_end_date_utc = future_datetime.astimezone(pytz.UTC)

    season_end_milliseconds = int(
        season_end_date_utc.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000
    )

    return start_milliseconds, end_milliseconds, season_end_milliseconds, repeated_days


async def get_club_id_from_club_staff_user(user):
    """
    get club id from the jwt for club or staff user
    """

    if user[1].get("user_type") is None:
        raise_exception(message="User Type could NOT be verified!")

    if user[1]["user_type"] == "STAFF":
        return user[1]["club_id"]

    elif user[1]["user_type"] == "CLUB":
        return user[0]
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have the permission!",
        )


async def get_user_id_for_player(user):
    """
    get user id from the jwt for player
    """

    if user[1].get("user_type") is None:
        raise_exception(message="User Type could NOT be verified!")

    if user[1]["user_type"] == "STAFF":
        return None

    elif user[1]["user_type"] == "CLUB":
        return None
    elif user[1]["user_type"] == "PLAYER":
        firebaseUID = user[0]
        user_info = await database.get_player_user_info_db(firebaseUID)
        if not user_info:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Player info not exist",
            )
        return str(user_info["mongodb_id"])
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have the permission!",
        )


async def get_dict_of_datetime_with_30_miutes_slots_between_provided_epoch(
    start_time: datetime.datetime, end_time: datetime.datetime
):
    """
    Generate a dictionary of datetime slots with 30-minute intervals between the provided start and end times.

    Args:
        start_time (datetime.datetime): Start time.
        end_time (datetime.datetime): End time.

    Returns:
        dict: Dictionary with datetime slots as keys and default values.
    """

    try:
        all_possible_dates: Dict[str, int] = {}

        while start_time <= end_time:
            all_possible_dates[start_time.strftime("%Y-%m-%d %H:%M")] = 0
            start_time += datetime.timedelta(minutes=30)

        return all_possible_dates
    except Exception as e:
        raise_exception(e=e)


async def generate_time_slots_fixture_for_provided_time_with_hours_and_minutes(
    start_time: str,
    end_time: str,
    default_value: Union[int, None] = 0,
    time_gap: int = 30,
):
    """
    Generate a time slots fixture within the provided time range with specified time gap.

    Args:
        start_time (str): Start time in the format "%H:%M".
        end_time (str): End time in the format "%H:%M".
        default_value (Union[int, None], optional): Default value for each time slot. Defaults to 0.
        time_gap (int, optional): Time gap between time slots in minutes. Defaults to 30.

    Returns:
        dict: Time slots fixture with time slots as keys and default values.
    """

    try:
        opening_time = datetime.datetime.strptime(start_time, "%H:%M")
        closing_time = datetime.datetime.strptime(end_time, "%H:%M")

        time_slots_fixture = {
            str(opening_time + datetime.timedelta(minutes=time)).split()[1][
                :5
            ]: default_value
            for time in range(
                0, int((closing_time - opening_time).total_seconds()) // 60, time_gap
            )
        }

        return time_slots_fixture
    except Exception as e:
        raise_exception(e=e)


async def calculate_total_hours_difference(start_time: str, end_time: str):
    """
    Calculate the total hours between two time points.

    Args:
        start_time (str): Start time in the format "%H:%M".
        end_time (str): End time in the format "%H:%M".

    Returns:
        float: Total hours between the start and end times.
    """

    # Define the start and end times
    start_strptime = datetime.datetime.strptime(start_time, "%H:%M")
    end_strptime = datetime.datetime.strptime(end_time, "%H:%M")

    # Calculate the time difference
    time_difference = end_strptime - start_strptime

    # Extract the total hours from the time difference
    total_hours = time_difference.total_seconds() / 3600
    return total_hours


async def hash_string_sha256(input_string):
    # Encode the input string to bytes
    input_bytes = input_string.encode("utf-8")

    # Create a SHA-256 hash object
    sha256_hash = hashlib.sha256()

    # Update the hash object with the input bytes
    sha256_hash.update(input_bytes)

    # Get the hexadecimal representation of the hash digest
    hashed_string = sha256_hash.hexdigest()

    return hashed_string


async def generate_token(input_string: str):
    secret_key = config_loader.email_unsubscribe_secret_key
    hmac_hash = hmac.new(secret_key.encode(), input_string.encode(), hashlib.sha256)
    token = hmac_hash.hexdigest()
    token = token[:32]
    return token


async def get_email_body(email_content):
    with open("templates/email.html", "r") as file:
        email_body = file.read()
        return email_body.replace("{{ EMAIL_CONTENT }}", email_content)


def is_valid_firebase_id(id):
    return bool(re.compile(r"^[a-zA-Z0-9-_]{20,40}$").match(id))


async def hours_to_mins(time: str):
    hour, min = time.split(":")
    return int(hour) * 60 + int(min)


async def get_mins_from_timestamp(start, end, timezone):
    # convert UTC start timestamp to local timezone timestamp
    start_time = convert_utc_ms_to_timezone_ms(start, timezone)

    # convert UTC end timestamp to local timezone timestamp
    end_time = convert_utc_ms_to_timezone_ms(end, timezone)

    start_day = await ms_to_day_of_the_week(start_time)
    end_day = await ms_to_day_of_the_week(end_time)

    start_time = convert_utc_ms_to_timezone_datetime(start, timezone)
    end_time = convert_utc_ms_to_timezone_datetime(end, timezone)

    start_time = str(start_time.replace(tzinfo=None))
    end_time = str(end_time.replace(tzinfo=None))

    added_mins = 0 if start_day == end_day else 1440
    start_time = await hours_to_mins(start_time.split(" ")[1][:5])
    end_time = (await hours_to_mins(end_time.split(" ")[1][:5])) + added_mins
    return {
        "start_time": start_time,
        "end_time": end_time,
        "start_day": start_day,
        "end_day": end_day,
        "added_mins": added_mins,
    }


def get_today_utc_start_time_in_miliseconds():
    now = datetime.datetime.now(datetime.timezone.utc)
    today_time = (
        int(
            datetime.datetime(
                now.year, now.month, now.day, 0, 0, 0, tzinfo=datetime.timezone.utc
            ).timestamp()
        )
        * 1000
    )
    return today_time


async def convert_utc_ms_to_timezone_date_str(utc_timestamp_ms, timezone):
    """
    Converts a UTC epoch timestamp (in milliseconds) to the specified timezone and returns formatted string.

    Args:
        utc_timestamp_ms (int): The epoch timestamp in UTC (in milliseconds).
        timezone (str): The timezone to convert the timestamp to.

    Returns:
        str: returns formatted string.
    """
    target_timezone = pytz.timezone(timezone)
    # Convert UTC timestamp to datetime object
    utc_datetime = datetime.datetime.fromtimestamp(
        utc_timestamp_ms / 1000.0, target_timezone
    )
    # return date string
    return utc_datetime.strftime("%Y-%m-%d %H:%M:%S")


async def convert_date_to_milliseconds(date: str) -> int:
    formatted_date = datetime.datetime.strptime(date, "%Y-%m-%d")
    milliseconds: int = int(
        formatted_date.replace(tzinfo=datetime.timezone.utc).timestamp() * 1000
    )
    return milliseconds
