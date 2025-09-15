import time
from typing import Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Body, Depends, Query, Request, status

import database
import internal
import schemas
import utils
from background_tasks import insert_anonymous_user_data
from CONSTANTS import CLUB_SPORT_TYPES, RADIUS_IN_KM
from log import logger

router = APIRouter()


@router.post(
    path="/nearby_clubs",
    response_model=schemas.FilteredClubResponses,
    status_code=status.HTTP_200_OK,
)
async def get_nearby_clubs(
    request_body: schemas.ClubFilters,
    radius: RADIUS_IN_KM,
    background_tasks: BackgroundTasks,
    player_id: str = Query(example="NT9vp7ONfxcZTUAmxDOZ7EymCFX2"),
    latitude: float = Query(example=12.9716, gte=-90, lte=90),
    longitude: float = Query(example=77.5946, gte=-180, lte=180),
    limit_for_registered: int = 0,
    skip_for_registered: int = 0,
    limit_for_non_registered: int = 0,
    skip_for_non_registered: int = 0,
    # current_user_uid: str = Depends(internal.get_current_user),
):
    nearby_clubs = await internal.get_filtered_clubs_from_db(
        latitude=latitude,
        longitude=longitude,
        radius=radius,
        request_body=request_body,
        current_user_uid=player_id,
        limit_for_registered=limit_for_registered,
        skip_for_registered=skip_for_registered,
        limit_for_non_registered=limit_for_non_registered,
        skip_for_non_registered=skip_for_non_registered,
    )
    background_tasks.add_task(
        insert_anonymous_user_data, player_id, latitude, longitude
    )
    return {
        "filtered_clubs": nearby_clubs,
    }


## No need to get favourite clubs separately. We can just filter the nearby clubs with
## following = True to get the favourite clubs
# @router.post(
#     path="/fav_clubs",
#     # response_model=schemas.NearbyFavouriteClubsResponse,
#     status_code=status.HTTP_200_OK,
# )
# async def get_favourite_clubs(
#     latitude: float,
#     longitude: float,
#     request_body: schemas.ClubFilters,
#     limit: int = 0,
#     skip: int = 0,
#     current_user_uid: str = Depends(internal.get_current_user),
# ):

#     filtered_clubs = await internal.get_filtered_clubs_from_db(
#         latitude=latitude,
#         longitude=longitude,
#         request_body=request_body,
#         current_user_uid=current_user_uid,
#         limit=limit,
#         skip=skip,
#     )

#     filtered_clubs[:] = [club for club in filtered_clubs if club["following"]]

#     return {
#         "favourite_clubs": filtered_clubs,
#     }


@router.post(
    path="/search_nearby_clubs",
    response_model=schemas.SearchedNearbyClubResponses,
    status_code=status.HTTP_200_OK,
)
async def search_nearby_clubs(
    search_club_name: str,
    request_body: schemas.ClubFilters,
    player_id: str = Query(example="NT9vp7ONfxcZTUAmxDOZ7EymCFX2"),
    radius: Optional[RADIUS_IN_KM] = None,
    latitude: float = Query(example=12.9716, gte=-90, lte=90),
    longitude: float = Query(example=77.5946, gte=-180, lte=180),
    limit_for_registered: int = 0,
    skip_for_registered: int = 0,
    limit_for_non_registered: int = 0,
    skip_for_non_registered: int = 0,
    current_user_uid: str = Depends(internal.get_current_user),
):
    if player_id.strip() == "":
        player_id = current_user_uid[0]

    searched_clubs, total_clubs = await internal.get_searched_clubs_from_db(
        search_club_name=search_club_name,
        latitude=latitude,
        longitude=longitude,
        radius=radius,
        request_body=request_body,
        current_user_uid=player_id,
        limit_for_registered=limit_for_registered,
        skip_for_registered=skip_for_registered,
        limit_for_non_registered=limit_for_non_registered,
        skip_for_non_registered=skip_for_non_registered,
    )

    return {
        "total_clubs": total_clubs,
        "searched_clubs": searched_clubs,
    }


@router.post(
    path="/search_clubs",
    response_model=schemas.SearchedClubResponses,
    status_code=status.HTTP_200_OK,
)
async def search_clubs(
    request_body: schemas.ClubFilters,
    search_club_name: Optional[str] = None,
    limit: int = 0,
    skip: int = 0,
):
    (
        searched_clubs,
        total_clubs,
    ) = await internal.get_searched_clubs_without_radius_from_db(
        search_club_name=search_club_name,
        request_body=request_body,
        limit=limit,
        skip=skip,
    )

    return {
        "total_clubs": total_clubs,
        "searched_clubs": searched_clubs,
    }


@router.post(
    path="/slot_prices",
    response_model=schemas.AvailableSlotsResponses,
    status_code=status.HTTP_200_OK,
)
async def get_available_slots_with_prices(
    request_body: schemas.AvailableSlots,
    current_user_uid: str = Depends(internal.get_current_user),
):
    slots = await internal.get_available_slots_with_prices_from_db(request_body)

    return {
        "available_slots": await internal.format_available_slots_for_response(slots)
    }


@router.get(
    path="/all_courts_slot_prices",
    response_model=List[schemas.AllCourtsSlotPricesResponse],
    status_code=status.HTTP_200_OK,
)
async def get_all_available_courts_with_slots_and_prices(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    player_id: Optional[str] = Query(
        default=None, example="B4uEFjXmoocZqcxiyq2gnQ9X3u72"
    ),
    start_datetime: int = Query(example=1681840800000),
    end_datetime: int = Query(example=1681927199000),
    sport_type: Optional[CLUB_SPORT_TYPES] = None,
    exclude_14_days: Optional[bool] = Query(default=True, example=False),
    court_ids: Optional[List[str]] = None,
    season_id: Optional[str] = None,
):
    # flake8: noqa: C901
    future_days_for_all_sport_ms = {}  # type: ignore
    future_days_for_all_sport = {}  # type: ignore
    future_sport_booking_days = []  # type: ignore
    all_sport_check = False

    default_future_booking_days_dict = (
        await database.get_default_future_booking_days_from_club_id(club_id)
    )

    assert default_future_booking_days_dict, "club info not found."

    future_days = default_future_booking_days_dict.get(
        "default_future_booking_days", 14
    )
    current_time = time.time() * 1000
    future_days_ms = current_time + int(future_days) * 24 * 60 * 60 * 1000

    if not exclude_14_days:
        future_days_ms = end_datetime

    if player_id:
        assert player_id.strip(), "Invalid player ID."  # type: ignore
        follower_doc = await database.get_player_membership_id_db(club_id, player_id)  # type: ignore
        if (
            follower_doc
            and "memberships" in follower_doc
            and len(follower_doc["memberships"]) > 0
        ):

            # Hashmap for membership information
            membership_docs = await database.get_membership_info_bulk(
                [
                    membership["membership_id"]
                    for membership in follower_doc["memberships"]
                ]
            )
            membership_infos = {str(item["_id"]): item for item in membership_docs}

            for membership in follower_doc["memberships"]:

                is_valid_membership = False

                # Check if membership is valid for the player
                start_time = membership["start_datetime"]
                end_time = membership.get("end_datetime", None)
                is_valid_player = False
                if end_time:
                    is_valid_player = start_time <= current_time <= end_time
                else:
                    is_valid_player = start_time <= current_time

                if is_valid_player:
                    membership_info = membership_infos[membership["membership_id"]]

                    if membership_info.get("end_date", None):
                        is_valid_membership = (
                            membership_info["start_date"]
                            <= current_time
                            <= membership_info["end_date"]
                        )
                    elif membership_info.get("type") == "Public":
                        is_valid_membership = (
                            membership_info.get("start_date") <= current_time
                        )

                if is_valid_membership:

                    membership_sport = membership_info.get("sports", [])
                    if sport_type:
                        # If sport_type is specified, find the maximum member_future_booking_days for that sport
                        future_sport_booking_days.extend(
                            sport.get("member_future_booking_days", future_days)
                            for sport in membership_sport
                            if sport.get("sport_type") == sport_type
                        )
                        if future_sport_booking_days:
                            max_future_booking_days = max(future_sport_booking_days)
                            future_days = max(future_days, max_future_booking_days)
                            future_days_ms = max(
                                future_days_ms,
                                current_time
                                + int(max_future_booking_days) * 24 * 60 * 60 * 1000,
                            )

                    else:
                        # If sport_type is not specified, find the maximum member_future_booking_days for each sport
                        for sport in membership_sport:
                            sport_type_key = sport.get("sport_type")
                            future_days_for_all_sport[sport_type_key] = max(
                                future_days_for_all_sport.get(
                                    sport_type_key, future_days
                                ),
                                sport.get("member_future_booking_days"),
                            )
                            future_days_for_all_sport_ms[
                                sport_type_key
                            ] = current_time + max(
                                future_days_for_all_sport_ms.get(
                                    sport_type_key, future_days_ms
                                ),
                                int(future_days_for_all_sport[sport_type_key])
                                * 24
                                * 60
                                * 60
                                * 1000,
                            )
                        all_sport_check = True

    elif exclude_14_days:
        future_days_ms = current_time + 14 * 24 * 60 * 60 * 1000

    if not all_sport_check:
        if future_days_ms < start_datetime:
            logger.info(
                f"Selected datetime exceeds {future_days} days from current date"
            )
            return []

    if court_ids:
        all_courts = await database.get_all_court_info_db_by_court_ids(
            court_ids=court_ids
        )
    else:
        # Get all courts for the club
        all_courts = await database.get_all_court_info_db(
            club_id=club_id, sport_type=sport_type
        )

    # If no courts found, raise exception
    if not all_courts:
        utils.raise_exception(
            message="No courts found for the club",
            status_code=status.HTTP_404_NOT_FOUND,
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Get the active pricelist of the club
    active_pricelist = await internal.get_active_pricelist_from_db(
        club_id=club_id, start_date=start_datetime, end_date=end_datetime
    )
    if not active_pricelist:
        utils.raise_exception(
            message="No active pricelist found for the club",
            status_code=status.HTTP_404_NOT_FOUND,
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Get the available slots with prices for each court
    for court in all_courts:
        if all_sport_check:
            court_sport_type = court["sport_type"]
            if start_datetime > future_days_for_all_sport_ms.get(
                court_sport_type, future_days_ms
            ):
                continue
            request_body = schemas.AvailableSlots(
                club_id=club_id,
                court_id=court["_id"],
                price_list_id=active_pricelist["_id"],
                start_datetime=max(start_datetime, active_pricelist["start_date"]),
                end_datetime=min(end_datetime, active_pricelist["end_date"]),
            )
            court["future_booking_days"] = future_days_for_all_sport.get(
                court_sport_type, future_days
            )

        else:
            # Validate the request body
            request_body = schemas.AvailableSlots(
                club_id=club_id,
                court_id=court["_id"],
                price_list_id=active_pricelist["_id"],
                start_datetime=max(start_datetime, active_pricelist["start_date"]),
                end_datetime=min(end_datetime, active_pricelist["end_date"]),
            )
            court["future_booking_days"] = future_days

        # Get the available slots with prices for the court
        slots = await internal.get_available_slots_with_prices_from_db(
            request_body, season_id
        )

        # Format the response
        court["available_slots"] = await internal.format_available_slots_for_response(
            slots
        )

        # Add future_booking_days

    # Clear all_courts of empty courts and slots with zero price
    all_courts = await internal.remove_empty_courts_zero_slots(all_courts)

    # add payment_method
    club_paymentt_method = await database.get_club_payment_methods_db(club_id)
    for item in all_courts:
        item["payment_methods"] = club_paymentt_method.get("payment_methods", None)

    return all_courts


@router.get(
    path="/all_courts_slot_prices_v2",
    response_model=schemas.AllCourtsSlotPricesV2Response,
    status_code=status.HTTP_200_OK,
)
async def get_all_available_courts_with_slots_and_prices_v2(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    player_id: Optional[str] = Query(
        default=None, example="B4uEFjXmoocZqcxiyq2gnQ9X3u72"
    ),
    start_datetime: int = Query(example=1681840800000),
    end_datetime: int = Query(example=1681927199000),
    sport_type: Optional[CLUB_SPORT_TYPES] = None,
    exclude_14_days: bool = Query(default=True, example=False),
):
    # Calculate adjusted end datetime to include all slots for the day before
    adjusted_start_datetime = end_datetime + (60 * 1000) - (24 * 60 * 60) * 1000
    # Fetch all available slots within the adjusted time window
    all_slots = await get_all_available_courts_with_slots_and_prices(
        club_id,
        player_id,
        adjusted_start_datetime,
        end_datetime,
        sport_type,
        exclude_14_days,
    )

    slots = await internal.generate_slots(all_slots)

    # Filter slots and unique start times before start_datetime
    filtered_slots = [
        slot for slot in slots["allSlots"] if slot["startTimestamp"] >= start_datetime
    ]
    filtered_unique_start_times = [
        time for time in slots["uniqueStartTimes"] if time >= start_datetime
    ]

    # Update slots dictionary with filtered data (optional)
    slots["allSlots"] = filtered_slots
    slots["uniqueStartTimes"] = filtered_unique_start_times

    # Create and return the response object using the schema
    return schemas.AllCourtsSlotPricesV2Response(**slots)  # Unpack slots dictionary


@router.get(
    path="/custom_court_slots_price_list",
    response_model=schemas.AllCourtsSlotPricesV2Response,
    status_code=status.HTTP_200_OK,
)
async def get_all_available_courts_with_slots_and_prices_custom_court_and_duration(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    start_datetime: int = Query(example=1681840800000),
    end_datetime: int = Query(example=1681927199000),
    sport_type: Optional[CLUB_SPORT_TYPES] = None,
    exclude_14_days: bool = Query(default=True, example=False),
    current_user_uid: str = Depends(internal.get_current_user),
    court_ids: Optional[List[str]] = Query(
        default=None, example=["649ab562b77eab7a77ff3f5e", "66558dc859ed139f9ace007a"]
    ),
    slot_duration: int = Query(example=60),
    season_id: Optional[str] = None,
):
    player_id = current_user_uid[0]
    # Calculate adjusted end datetime to include all slots for the day before
    adjusted_start_datetime = end_datetime - (24 * 60 * 60) * 1000

    # Fetch all available slots within the adjusted time window
    all_slots = await get_all_available_courts_with_slots_and_prices(
        club_id,
        player_id,
        adjusted_start_datetime,
        end_datetime,
        sport_type,
        exclude_14_days,
        court_ids,
        season_id,
    )

    slots = await internal.generate_slots_by_court_and_duration(
        all_slots, slot_duration
    )

    # Filter slots and unique start times before start_datetime
    filtered_slots = [
        slot for slot in slots["allSlots"] if slot["startTimestamp"] >= start_datetime
    ]
    filtered_unique_start_times = [
        time for time in slots["uniqueStartTimes"] if time >= start_datetime
    ]

    # Update slots dictionary with filtered data (optional)
    slots["allSlots"] = filtered_slots
    slots["uniqueStartTimes"] = filtered_unique_start_times

    # Create and return the response object using the schema
    return schemas.AllCourtsSlotPricesV2Response(**slots)  # Unpack slots dictionary


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def book_a_court_by_player(
    request_body: schemas.PlayerBookCourt,
    club_id: str = Query(example="JzFpAiiSDHbasC6YzxFsiO0kQ0S2"),
    transaction_required: bool = Query(default=True),
    user=Depends(internal.player_check),
):
    """Endpoint to Book a Court ONLY AFTER successful payment by the PAYMENT ENDPOINT"""

    logger.info(
        f"Path: {utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno} \nPlayer booking custom claims: {user}, \nRequest body: {request_body}, \nclub_id: {club_id}, \ntransaction_required: {transaction_required}"
    )
    return await internal.add_players_to_booking(
        request_body, club_id, user, transaction_required
    )


@router.get(
    path="/crud",
    response_model=schemas.GetBookCourt,
    status_code=status.HTTP_200_OK,
)
async def get_booking_info_by_player(
    book_id: str, current_user_uid: str = Depends(internal.get_current_user)
):
    booking_info = await internal.get_booking_info_db(
        book_id, activity="Book Court", is_club=False
    )

    if booking_info is None:
        utils.raise_exception(
            message=f"Booking Info Not Found with id: {book_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # if booking_info["created_by"] != current_user_uid:
    #     utils.raise_exception(
    #         message="You CANNOT view others' booking INFO !!!",
    #         path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
    #     )

    return booking_info


@router.get(
    path="/",
    response_model=schemas.PlayerBookCourtResponses,
    status_code=status.HTTP_200_OK,
)
async def get_all_bookings_by_player(
    player_id: str,
    current_user_uid: str = Depends(internal.get_current_user),
):
    # if player_id != current_user_uid:
    #     utils.raise_exception(message="You CANNOT view others' bookings !!!",
    #     path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
    # )

    return {
        "booked_courts": await internal.get_all_bookings_by_player_from_db(
            player_id=player_id
        )
    }


@router.delete(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def remove_court_booking_by_player(
    activity_records_id: str,
    request: Request,
    user=Depends(internal.player_check),
):
    """
    Router
    Delete Booking for the given book_id.
    Args:
        club_id: str
        activity_records_id: str
        recurrence: bool
    Returns:
        schemas.POSTResponse
    """

    return await internal.delete_booking_by_player(
        activity_records_id=activity_records_id, user=user, request=request
    )


@router.get(
    path="/slot_available",
    response_model=schemas.SlotAvailable,
    status_code=status.HTTP_200_OK,
)
async def court_slot_available(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    court_id: str = Query(example="649944d975751c2b7f1f321e"),
    start_datetime: int = Query(example=1681840800000),
    end_datetime: int = Query(example=1681927199000),
    current_user_uid: str = Depends(internal.get_current_user),
):
    return {
        "is_slot_available": await internal.is_court_slot_available(
            club_id, court_id, start_datetime, end_datetime
        )
    }


# current_user_uid: str = Depends(internal.get_current_user)
@router.post(
    path="/v2/search_nearby_clubs",
    response_model=schemas.SearchedNearbyClubResponses,
    status_code=status.HTTP_200_OK,
)
async def search_nearby_clubs_v2(
    search_club_name: str,
    request_body: schemas.ClubFilters,
    player_id: str = Query(example="uGJn40Ymk1ZcVWRyJONrOxVWFq82"),
    radius: Optional[RADIUS_IN_KM] = None,
    latitude: float = Query(example=12.9716, gte=-90, lte=90),
    longitude: float = Query(example=77.5946, gte=-180, lte=180),
    limit_for_registered: int = 0,
    skip_for_registered: int = 0,
    limit_for_non_registered: int = 0,
    skip_for_non_registered: int = 0,
    current_user_uid: str = Depends(internal.get_current_user),
):
    if player_id.strip() == "":
        player_id = current_user_uid[0]

    searched_clubs, total_clubs = await internal.get_searched_clubs_from_db(
        search_club_name=search_club_name,
        latitude=latitude,
        longitude=longitude,
        radius=radius,
        request_body=request_body,
        current_user_uid=player_id,
        limit_for_registered=limit_for_registered,
        skip_for_registered=skip_for_registered,
        limit_for_non_registered=limit_for_non_registered,
        skip_for_non_registered=skip_for_non_registered,
        search_by_city=True,
    )

    return {
        "total_clubs": total_clubs,
        "searched_clubs": searched_clubs,
    }


@router.post(
    path="/check_overlap",
    response_model=List[Optional[Dict]],
    status_code=status.HTTP_200_OK,
)
async def check_for_overlaps(
    request_body: schemas.UpdateActivityRecord = Body(
        ...,
        example={
            "court_ids": ["66558dc859ed139f9ace007a", "649ab562b77eab7a77ff3f5e"],
            "start_datetime": 1718409600000,
            "end_datetime": 1718413200000,
        },
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    current_user_uid: str = Depends(internal.get_current_user),
):
    return await internal.check_for_overlaps(club_id, request_body.dict())
