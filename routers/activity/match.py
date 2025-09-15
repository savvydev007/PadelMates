from datetime import datetime
from typing import List, Union

import pytz
from bson import ObjectId
from fastapi import APIRouter, Body, Depends, Query, status

import database
import internal
import schemas
import utils
from CONSTANTS import DEFAULT_LEVEL_SYSTEM, PERMISSION_USER_TYPE, USER_TYPE
from log import LoggingRoute, logger
from utils import raise_non_http_exception

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def book_a_match(
    request_body: schemas.BookMatch = Body(
        ..., examples=schemas.BookMatch.Config.schema_extra["examples"]
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router:Create a Match booking.

    Args:
        club_id (str) : ID of club.
        request_body: schemas.BookMatch

    Returns:
        JSONResponse: schemas.POSTResponse / schemas.GlobalExceptionResponse
    """

    await utils.user_auth(club_id, user)

    user_type = user[1]["user_type"]
    activity_match = request_body.dict()
    activity_match["created_by"] = user[0]

    updated_min_level = await database.update_level(
        request_body=request_body, current_level=request_body.min_level, club_id=club_id
    )
    updated_max_level = await database.update_level(
        request_body=request_body, current_level=request_body.max_level, club_id=club_id
    )
    request_body.min_level = updated_min_level
    activity_match["min_level"] = updated_min_level
    request_body.max_level = updated_max_level
    activity_match["max_level"] = updated_max_level
    request_body.min_level = updated_min_level

    # Get club name and image
    club_info = await database.get_club_name_photo_db(club_id=club_id)
    if not club_info:
        utils.raise_exception(
            message="Club not found.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # participants = [
    #     {
    #         "userId": club_id,
    #         "name": club_info.get("name", ""),
    #         "image": club_info.get("photo_url", ""),
    #     }
    # ]
    # if request_body.managed_by:
    #     # Get managed by name and image
    #     managed_by_info = await database.get_staff_id_name_photo_db(
    #         request_body.managed_by
    #     )
    #     if managed_by_info:
    #         participants.append(
    #             {
    #                 "userId": request_body.managed_by,
    #                 "name": managed_by_info.get("name", ""),
    #                 "image": managed_by_info.get("photo_url", ""),
    #             }
    #         )
    participants: List[str] = []

    activity_match["title"] = "Match by CLUB"

    if request_body.recurrent.status is False:
        try:
            expire_at = await utils.create_expiration_date_for_training_tournament(
                request_body.start_datetime,
                request_body.cancellation.auto_cancel_time,  # type: ignore
                request_body.cancellation.min_no_player,  # type: ignore
            )

        except Exception as e:
            logger.error(e)
            expire_at = None

        (
            activity_record,
            activity,
            _,
        ) = await database.insert_activity_and_activity_record_checking_overlap(
            activity_match, club_id, expire_at, None
        )
        if activity_record is None:
            utils.raise_exception(
                message="Time overlap with other activity.",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        chat_name = f"{club_info.get('name', '')} - {datetime.fromtimestamp(request_body.start_datetime/1000, pytz.timezone(club_info['timezone'])).strftime('%d %b')}"
        await database.create_chatchannel_doc_db(
            chatchannels_doc={
                "_id": ObjectId(activity_record.upserted_id),
                "name": chat_name,
                "image": club_info.get("photo_url", ""),
                "gameType": "match",
                "chatType": "group",
                "participants": participants,
            }
        )

        try:
            await internal.create_event_logs_from_activity_record_id(
                club_id=club_id,
                event_type="ACTIVITY_CREATE",
                source_title=activity_match["title"],
                activity_record_id=str(activity_record.upserted_id),
                source_type=request_body.activity,
                source_sub_type=request_body.match_type,
                logged_in_user=user,
                update_detail=None,
                description=activity_match["title"],
                impacted_users_detail=[],
            )
        except Exception as e:
            raise ValueError(f"Failed to create event logs: {e}")

        return {
            "status_code": status.HTTP_201_CREATED,
            "success": True,
            "message": "Booked court successfully.",
            "user": {
                "club_id": club_id,
                "booked_by": user[0],
                "user_type": user_type,
                "book_id": str(activity_record.upserted_id),
                "activity_id": str(activity.inserted_id),
            },
        }

    booking = await internal.create_booking_db(club_id, user, request_body)
    if booking["overlap"]:
        utils.raise_exception(
            message=f"Time overlap: {booking['info']}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    activity_record_ids = booking["info"]["activity_id"]
    activity_list = booking["info"]["activity_list"]

    chatchannels_docs = [
        {
            "_id": ObjectId(activity_record_id),
            "name": f"{club_info.get('name', '')} - {datetime.fromtimestamp(activity_list_doc['start_datetime'] / 1000, pytz.timezone(club_info['timezone'])).strftime('%d %b')}",
            "image": club_info.get("photo_url", ""),
            "gameType": "match",
            "chatType": "group",
            "participants": participants,
        }
        for activity_record_id, activity_list_doc in zip(
            activity_record_ids, activity_list
        )
    ]
    await database.create_multiple_chatchannel_docs_db(
        chatchannels_docs=chatchannels_docs
    )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Booked match successfully.",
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
    response_model=Union[schemas.GetBookMatch, schemas.GetBookedByPlayers],
    status_code=status.HTTP_200_OK,
)
async def get_booking_info(activity_id):
    """Router: Get a Match booking.

    Args:
        activity_id (str) : ID of booking.

    Returns:
        Union[schemas.GetBookMatch, schemas.GetBookedByPlayers]
    """
    return await internal.get_booking_info_db(activity_id, activity="Match")


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_match_book_info(
    activity_records_id: str,
    request_body: schemas.UpdateBookMatch = Body(
        ..., examples=schemas.UpdateBookMatch.Config.schema_extra["examples"]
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
    try:
        await utils.user_auth(club_id, user)

        updated_min_level = await database.update_level(
            request_body=request_body,
            current_level=request_body.min_level,
            club_id=club_id,
        )
        updated_max_level = await database.update_level(
            request_body=request_body,
            current_level=request_body.max_level,
            club_id=club_id,
        )
        request_body.min_level = updated_min_level
        request_body.max_level = updated_max_level

        info = await internal.update_booking_db(
            club_id, request_body, activity_records_id
        )

        if info["overlap"] is True:
            utils.raise_exception(
                message=f"Time overlap: {info['message']}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        info = await internal.update_booking_db(
            club_id, request_body, activity_records_id
        )

        if info["overlap"] is True:
            utils.raise_exception(
                message=f"Time overlap: {info['message']}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        elif info["data"] is None:
            utils.raise_exception(
                message=f"Booking not found for activity_id: {activity_records_id}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        try:
            await internal.create_event_logs_for_update_activity(
                activity_records_id, request_body.dict(exclude_none=True), club_id, user
            )
            await internal.create_payload_and_send_notifications(
                club_id, activity_records_id, request_body, user
            )
        except Exception as e:
            raise_non_http_exception(e=e)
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


@router.get(
    deprecated=True,
    path="/get_participants_list",
    response_model=List[schemas.MatchPlayerInfo],
    status_code=status.HTTP_200_OK,
)
async def get_player_list(activity_record_id: str):
    """Router: Get all participants.

    Args:
        activity_record_id: str

    Returns:
        List[schemas.PlayerInfo]
    """

    return await internal.get_player_list_db(activity_record_id)


@router.post(
    path="/notification_for_available_games",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def send_notification_calender(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    start_datetime: int = Query(example=1696118400000),
    end_datetime: int = Query(example=1698796800000),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Send notifications for all matches.

    Args:
        activity_records_id: str
    """
    await utils.user_auth(club_id, user)
    logger.info(f"Send notification for training requested by: club_id {club_id}")
    message = await internal.send_notification_calender_db(
        club_id,
        activity_type="Match",
        start_datetime=start_datetime,
        end_datetime=end_datetime,
    )
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": message is not None,
        "message": f"{message}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }
