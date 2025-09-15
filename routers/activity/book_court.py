from typing import List

from fastapi import APIRouter, Body, Depends, Query, status

import database
import internal
import schemas
import utils
from CONSTANTS import PERMISSION_USER_TYPE, USER_TYPE
from log import LoggingRoute, logger
from utils import raise_non_http_exception

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def book_a_court(
    request_body: schemas.BookCourt = Body(
        ..., examples=schemas.BookCourt.Config.schema_extra["examples"]
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Create a Court booking.

    Args:
        club_id (str) : ID of club.
        request_body: schemas.BookCourt

    Returns:
        JSONResponse: schemas.POSTResponse / schemas.GlobalExceptionResponse
    """

    await utils.user_auth(club_id, user)

    user_type = user[1]["user_type"]
    activity_book_court = request_body.dict()
    activity_book_court["created_by"] = user[0]
    logger.info(f"Book court requested by: {user[0]}")

    user_info = await database.get_user_types_id_name_photo(
        user[0], PERMISSION_USER_TYPE[user_type]
    )
    club_info = await database.get_club_name_photo_db(club_id)
    if not club_info:
        utils.raise_exception(
            message="Club info not found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    activity_book_court["title"] = "Book Court by CLUB"
    if request_body.cancellation and request_body.cancellation.cancellation_period:
        activity_book_court["cancellation"] = {
            "cancellation_period": request_body.cancellation.cancellation_period
        }
    else:
        activity_book_court["cancellation"] = {
            "cancellation_period": club_info.get("default_cancellation_time_booking")
            or 21600000
        }

    if request_body.category == "facility":
        request_body.total_price = 0
        request_body.discount = 0
        activity_book_court["total_price"] = 0
        activity_book_court["discount"] = 0
        activity_book_court[
            "title"
        ] = f"Facility booked by {user_type}: {user_info['name']}"

    if request_body.recurrent.status is False:
        (
            activity_record,
            activity,
            _,
        ) = await database.insert_activity_and_activity_record_checking_overlap(
            activity_book_court, club_id, None, None
        )
        if activity_record is None:
            utils.raise_exception(
                message="Time overlap with other activity.",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        try:
            # Created event logs
            await internal.create_event_logs_from_activity_record_id(
                club_id=club_id,
                event_type="ACTIVITY_CREATE",
                source_title=f"Book Court by {user_type}: {user_info['name']}",
                activity_record_id=str(activity_record.upserted_id),
                source_type=request_body.activity,
                source_sub_type=request_body.category,
                logged_in_user=user,
                update_detail=None,
                description=f"Book Court by {user_type}: {user_info['name']}",
                impacted_users_detail=[],
            )
        except Exception as e:
            raise_non_http_exception(e=e)

        return {
            "status_code": status.HTTP_201_CREATED,
            "success": True,
            "message": "Booked court successfully.",
            "user": {
                "club_id": club_id,
                "booked_by": user[0],
                "user_type": user[1]["user_type"],
                "book_id": str(activity_record.upserted_id),
                "activity_id": str(activity.inserted_id),
            },
        }

    booking = await internal.create_booking_db(club_id, user, request_body)
    if booking["overlap"]:
        logger.warning(f"Book court overlap with: {booking['info']}")
        utils.raise_exception(
            message=f"Time overlap: {booking['info']}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Booked court successfully.",
        "user": {
            "club_id": club_id,
            "booked_by": user[0],
            "user_type": user[1]["user_type"],
            "book_id": [str(item) for item in booking["info"]["book_id"]],
            "activity_id": [str(item) for item in booking["info"]["activity_id"]],
        },
    }


@router.get(
    path="/crud",
    response_model=schemas.GetBookCourt,
    status_code=status.HTTP_200_OK,
)
async def get_booking_info(
    activity_id: str,
):
    """Get a Court booking.

    Args:
        activity_id (str) : ID of booking.

    Returns:
        schemas.GetBookCourt, schemas.GetBookedByPlayers
    """
    return await internal.get_booking_info_db(activity_id, activity="Book Court")


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_court_book_info(
    activity_records_id: str,
    request_body: schemas.UpdateBookCourt = Body(
        ..., examples=schemas.UpdateBookCourt.Config.schema_extra["examples"]
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update Club Membership for the given membership_id

    Args:
        club_id (str) : ID of club.
        activity_id (str) : ID of booking.
        request_body: schemas.BookCourt

    Returns:
        schemas.POSTResponse
    """
    await utils.user_auth(club_id, user)
    info = await internal.update_booking_db(club_id, request_body, activity_records_id)

    if info["overlap"] is True:
        utils.raise_exception(
            message=f"Time overlap: {info['message']}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    try:
        await internal.create_event_logs_for_update_activity(
            activity_records_id, request_body.dict(exclude_none=True), club_id, user
        )
        await internal.create_payload_and_send_notifications(
            club_id,
            activity_records_id,
            request_body,
            user,
        )
    except Exception as e:
        raise_non_http_exception(e=e)

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": info["message"],
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "new_ids": info["data"],
        },
    }


@router.patch(
    path="/add_player",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def add_player_book_court(
    activity_records_id: str,
    player_id: str,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Add a player to a book_court. Add to all activities if recurring.

    Args:
        activity_records_id: str
        player_id: str
        names: List[str]
    """
    await utils.user_auth(club_id, user)

    out = await internal.add_players_to_book_court_db(
        activity_records_id, [[player_id]], user=user
    )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": out["message"],
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "players": out["players"],
        },
    }


@router.get(
    path="/get_participants_list",
    response_model=List[schemas.PlayerInfo],
    status_code=status.HTTP_200_OK,
)
async def get_participants_list(
    activity_records_id: str,
):
    """Router: Get players from book_court.

    Args:
        activity_records_id: str

    Returns:
        List
    """

    return await internal.get_player_list_db(activity_records_id)


# @router.delete(
#     path="/crud",
#     response_model=schemas.POSTResponse,
#     status_code=status.HTTP_200_OK,
# )
# async def remove_court_booking(
#     club_id: str,
#     book_id: str,
#     activity_records_id: str,
#     recurrence: bool = False,
#     current_user_uid: str = Depends(internal.get_current_user),
# ):
#     """
#     Router
#     Delete Booking for the given book_id.
#     Args:
#         book_id (str) : ID of booking.
#     Returns:
#         schemas.POSTResponse
#     """

#     if club_id != current_user_uid:
#         raise HTTPException(
#             status_code=status.HTTP_403_FORBIDDEN,
#             detail="You don't have the permission!",
#         )
#     _ = await internal.remove_court_bookingdb(book_id, activity_records_id, recurrence)

#     return {
#         "status_code": status.HTTP_200_OK,
#         "success": True,
#         "message": f"Deleted court booking successfully. book_id: {book_id}",
#         "user": {
#             "_id": book_id,
#         },
#     }
