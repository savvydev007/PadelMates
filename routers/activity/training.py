from datetime import datetime
from typing import List, Union

import pytz
from bson import ObjectId
from fastapi import APIRouter, Body, Depends, Query, status

import database
import internal
import schemas
import utils
from CONSTANTS import DEFAULT_LEVEL_SYSTEM, JOIN_REQUEST_STATUS
from log import LoggingRoute, logger
from utils import raise_non_http_exception

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def book_a_training(
    request_body: schemas.BookTraining = Body(
        ..., examples=schemas.BookTraining.Config.schema_extra["examples"]
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Book a Training.

    Args:
        club_id (str) : ID of club.
        request_body: schemas.BookTraining

    Returns:
        JSONResponse: schemas.POSTResponse / schemas.GlobalExceptionResponse
    """

    await utils.user_auth(club_id, user)

    activity_training = request_body.dict()
    activity_training["created_by"] = user[0]

    # Get club name and image
    club_info = await database.get_club_name_photo_db(club_id=club_id)
    if not club_info:
        utils.raise_exception(
            message="Club not found.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    participants = [
        {
            "userId": club_id,
            "name": club_info.get("name", ""),
            "image": club_info.get("photo_url", ""),
        }
    ]
    if request_body.managed_by:
        # Get managed by name and image
        managed_by_info = await database.get_staff_id_name_photo_db(
            request_body.managed_by
        )
        if managed_by_info:
            participants.append(
                {
                    "userId": request_body.managed_by,
                    "name": managed_by_info.get("name", ""),
                    "image": managed_by_info.get("photo_url", ""),
                }
            )
    updated_min_level = await database.update_level(
        request_body=request_body, current_level=request_body.min_level, club_id=club_id
    )
    updated_max_level = await database.update_level(
        request_body=request_body, current_level=request_body.max_level, club_id=club_id
    )
    request_body.min_level = updated_min_level
    activity_training["min_level"] = updated_min_level
    request_body.max_level = updated_max_level
    activity_training["max_level"] = updated_max_level
    request_body.min_level = updated_min_level

    if request_body.recurrent.status is False:
        if "coach_id" in request_body.dict().keys():
            activity_info = request_body.dict()
            pipeline_match = {
                "coach_id": activity_info["coach_id"],
            }
            time_list = [
                (activity_info["start_datetime"], activity_info["stop_datetime"])
            ]
            coach_overlaps = await internal.overlap_in_coach_db(
                activity_info["activity"], pipeline_match, time_list
            )
            if coach_overlaps:
                coach_info = await internal.get_a_coach_from_db(
                    activity_info["coach_id"]
                )
                utils.raise_exception(
                    message=f"Can't create {activity_info['activity']}. {coach_info.get('name', 'Coach')} is not available for the selected date & time",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )

        try:
            expire_at = await utils.create_expiration_date_for_training_tournament(
                request_body.start_datetime,
                request_body.cancellation.auto_cancel_time,
                request_body.cancellation.min_no_player,
            )
        except Exception as e:
            logger.error(e)
            expire_at = None

        (
            activity_record,
            activity,
            _,
        ) = await database.insert_activity_and_activity_record_checking_overlap(
            activity_training, club_id, expire_at, None
        )

        if activity_record is None:
            utils.raise_exception(
                message="Time overlap with other activity.",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        await database.create_chatchannel_doc_db(
            chatchannels_doc={
                "_id": ObjectId(activity_record.upserted_id),
                # name format: Fri 1st Jan - 10:00 - 11:00
                # using request_body.start_datetime: timestamp in miliseconds and request_body.stop_datetime: timestamp in miliseconds, club_info["timezone"]
                "name": f"{request_body.title} {datetime.fromtimestamp(request_body.start_datetime/1000, pytz.timezone(club_info['timezone'])).strftime('%a %d %b')} - {datetime.fromtimestamp(request_body.start_datetime/1000, pytz.timezone(club_info['timezone'])).strftime('%H:%M')} - {datetime.fromtimestamp(request_body.stop_datetime/1000, pytz.timezone(club_info['timezone'])).strftime('%H:%M')}",
                "image": club_info.get("photo_url", ""),
                "gameType": "training",
                "chatType": "group",
                "participants": participants,
            }
        )

        try:
            await internal.create_event_logs_from_activity_record_id(
                club_id=club_id,
                event_type="ACTIVITY_CREATE",
                source_title=activity_training["title"],
                activity_record_id=str(activity_record.upserted_id),
                source_type=request_body.activity,
                source_sub_type=request_body.training_type,
                logged_in_user=user,
                update_detail=None,
                description=activity_training["title"],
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
        utils.raise_exception(
            message=f"{booking['info']}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    activity_record_ids = booking["info"]["activity_id"]
    activity_list = booking["info"]["activity_list"]
    chatchannels_docs = [
        {
            "_id": ObjectId(activity_record_id),
            "name": f"{datetime.fromtimestamp(activity_list_doc['start_datetime']/1000, pytz.timezone(club_info['timezone'])).strftime('%a %d %b')} - {datetime.fromtimestamp(activity_list_doc['start_datetime']/1000, pytz.timezone(club_info['timezone'])).strftime('%H:%M')} - {datetime.fromtimestamp(activity_list_doc['end_datetime']/1000, pytz.timezone(club_info['timezone'])).strftime('%H:%M')}",
            "image": club_info.get("photo_url", ""),
            "gameType": "training",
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
        "message": "Booked training successfully.",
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
    response_model=Union[schemas.GetBookTraining, schemas.GetBookedByPlayers],
    status_code=status.HTTP_200_OK,
)
async def get_training_info(activity_id):
    """Router: Get a Training.

    Args:
        activity_id (str) : ID of booking.

    Returns:
        Union[schemas.GetBookTraining, schemas.GetBookedByPlayers]
    """
    return await internal.get_booking_info_db(activity_id, activity="Training")


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_training_book_info(
    activity_records_id: str,
    request_body: schemas.UpdateBookTraining = Body(
        ..., examples=schemas.UpdateBookTraining.Config.schema_extra["examples"]
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update Club Membership for the given membership_id

    Args:
        club_id (str) : ID of club.
        request_body: schemas.BookTraining

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(club_id, user)

    updated_min_level = await database.update_level(
        request_body=request_body, current_level=request_body.min_level, club_id=club_id
    )
    updated_max_level = await database.update_level(
        request_body=request_body, current_level=request_body.max_level, club_id=club_id
    )
    request_body.min_level = updated_min_level
    request_body.max_level = updated_max_level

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
            club_id, activity_records_id, request_body, user, activity_type="training"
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


@router.get(
    deprecated=True,
    path="/get_participants_list",
    response_model=List[schemas.PlayerInfo],
    status_code=status.HTTP_200_OK,
)
async def get_player_list(activity_record_id: str):
    """Router: Get all participants.

    Args:
        activity_record_id: str

    Returns:
        List[str]
    """

    return await internal.get_player_list_db(activity_record_id)


@router.get(
    deprecated=True,
    path="/get_waiting_list",
    response_model=List[schemas.RequestList],
    status_code=status.HTTP_200_OK,
)
async def get_wait_list(activity_record_id: str):
    """Router: Get all players waiting to join.

    Args:
        activity_record_id: str

    Returns:
        List[Union[str, List[str]]]
    """

    return await internal.get_wait_list_db(activity_record_id, "Training")


@router.get(
    deprecated=True,
    path="/get_requests_list",
    response_model=List[schemas.RequestList],
    status_code=status.HTTP_200_OK,
)
async def get_requests_list(activity_record_id: str):
    """Router: Get all join requests.

    Args:
        activity_record_id: str

    Returns:
        List[Union[str, List[str]]]
    """

    return await internal.get_requests_list_db(activity_record_id, "Training")


@router.patch(
    deprecated=True,
    path="/update_join_request",
    response_model=List[str],
    status_code=status.HTTP_200_OK,
)
async def update_join_request(
    activity_joins_id: str,
    req: JOIN_REQUEST_STATUS,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update a request to "ACCEPTED" or "REJECTED".

    Args:
        activity_record_id: str
        player_id: str,
        req: str = "ACCEPTED" or "REJECTED"
    """
    await utils.user_auth(club_id, user)
    return await internal.update_join_request_db(activity_joins_id, req)


@router.patch(
    deprecated=True,
    path="/lock_slot",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def lock_slot_training(
    activity_records_id: str,
    names: List[List[str]],
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Lock a slot for a player.

    Args:
        activity_records_id: str
    """
    await utils.user_auth(club_id, user)
    out = await internal.lock_slot_db(activity_records_id, names, "Training")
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


@router.post(
    path="/notification_for_available_trainings",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def send_notification_calender(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    start_datetime: int = Query(example=1696118400000),
    end_datetime: int = Query(example=1698796800000),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Send notifications for all trainings.

    Args:
        activity_records_id: str
    """
    await utils.user_auth(club_id, user)
    message = await internal.send_notification_calender_db(
        club_id,
        activity_type="Training",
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
