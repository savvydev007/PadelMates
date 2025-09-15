import urllib.parse
from typing import Dict, List, Optional

from bson.objectid import ObjectId
from fastapi import APIRouter, Body, Depends, Query, Request, status

import database
import internal
import schemas
import utils
from CONSTANTS import (
    ACTIVITY_TYPE,
    DEFAULT_LIMIT,
    DEFAULT_MAX_LIMIT,
    JOIN_REQUEST_STATUS,
)
from log import LoggingRoute
from schemas.generic import ObjectIdStr
from utils import raise_non_http_exception

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=schemas.GetMultipleActivities,
    status_code=status.HTTP_200_OK,
)
async def get_multiple_activities(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    coach_ids: Optional[List[ObjectIdStr]] = Query(
        default=None, example=["64d4aa29c68a4908db2d9978"]
    ),
    start: int = Query(example="1708970400000"),
    end: int = Query(example="1709056800000"),
):
    """Router: Get multiple activities. Checks start_datetime field and does not include
    documents where start_datetime equals end.

    Args:
        club_id (str) : ID of club.
        coach_ids (List[str]): Optional - List of coach IDs.
        start (int) : start time in milliseconds
        end (int) : end time in milliseconds


    Returns:
        JSONResponse: schemas.POSTResponse / schemas.GlobalExceptionResponse
    """

    return {
        "activity_records": await internal.get_multiple_activitiesdb(
            club_id, coach_ids, start, end
        )
    }


@router.delete(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def remove_court_booking(
    request: Request,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    activity_records_id: str = Query(example="64358d25fceae1de27eba551"),
    recurrence: bool = False,
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Delete Booking for the given book_id.

    Args:
        club_id: str
        activity_records_id: str
        recurrence: bool

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(club_id, user)

    if recurrence:
        await internal.remove_recurring_activitydb(id=activity_records_id, user=user)
    else:
        await internal.remove_one_activitydb(
            id=activity_records_id,
            jwt=str(request.headers.get("Authorization")),
            user=user,
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Deleted court booking(s) successfully.",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_activity(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    from_court_id: str = Query(example="64259ec0811c4cb5dc27538f"),
    activity_records_id: str = Query(example="6437d19c404d44bb6f372b18"),
    request_body: schemas.UpdateActivityRecord = Body(
        ..., examples=schemas.UpdateActivityRecord.Config.schema_extra["examples"]
    ),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update the court and time of an activity.

    Args:
        activity_records_id: str
        request_body: schemas.UpdateActivityRecord

    Returns:
        schemas.POSTResponse
    """

    await utils.user_auth(club_id, user)

    overlap = await internal.update_activity_record_db(
        club_id, from_court_id, activity_records_id, request_body
    )

    if len(overlap.keys()) > 0:
        utils.raise_exception(
            message=f"{overlap['info']}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    activity_record = await internal.get_one_activitydb(activity_records_id)
    update_dict = schemas.UpdateDetail()
    update_dict.before = {
        "court_ids": activity_record.get("court_ids"),
        "start_datetime": activity_record.get("start_datetime"),
        "end_datetime": activity_record.get("end_datetime"),
        "expire_at": activity_record.get("expire_at"),
    }
    request_body_dict = request_body.dict(exclude_none=True)
    update_dict.after = request_body_dict
    try:
        # Created event logs
        await internal.create_event_logs_from_activity_record_id(
            club_id=club_id,
            event_type="ACTIVITY_EDIT",
            source_title="Activity update",
            activity_record_id=activity_records_id,
            source_type=activity_record.get("activity_type"),
            source_sub_type="",
            logged_in_user=user,
            update_detail=update_dict,
            description="Activity update",
            impacted_users_detail=[],
        )
        await internal.create_payload_and_send_notifications(
            club_id, activity_records_id, request_body, from_court_id, user
        )
    except Exception as e:
        raise_non_http_exception(e=e)
    # Notification sending

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Updated activity successfully.",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "activity_records_id": activity_records_id,
        },
    }


@router.patch(
    path="/remove_player",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def remove_player(
    request: Request,
    activity_records_id: str = Query(example="64358d25fceae1de27eba551"),
    player_id: str = Query(example="uGJn40Ymk1ZcVWRyJONrOxVWFq82"),
    refund: bool = Query(example=False),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Remove player. Checks start_datetime field and does not include
    documents where start_datetime equals end.

    Args:
        activity_records_id: str
        player_id: str
        refund: bool
        club_id: str
        current_user_uid: str

    Returns:
        schemas.POSTResponse
    """
    await utils.user_auth(club_id, user)
    player_id = urllib.parse.unquote(player_id)
    doc, remove_activity_record = await internal.remove_player_db(
        request, activity_records_id, player_id, refund, club_id, user
    )

    player_info = await database.get_user_info_for_event_db(player_id, "PLAYER")
    player_info["user_type"] = "PLAYER"
    activity_record = await internal.get_one_activitydb(activity_records_id)
    try:
        # Created event logs
        await internal.create_event_logs_from_activity_record_id(
            club_id=club_id,
            event_type="PLAYER_REMOVE",
            source_title="player remove from activity",
            activity_record_id=activity_records_id,
            source_type=activity_record.get("activity_type"),
            source_sub_type="player leave",
            logged_in_user=user,
            update_detail=None,
            description="player remove from activity",
            impacted_users_detail=[player_info],
        )
        if remove_activity_record:
            await database.remove_activity_records([ObjectId(activity_records_id)])
    except Exception as e:
        raise_non_http_exception(e=e)

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Player with id {player_id} has been removed from this activity.",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "activity_records_id": activity_records_id,
            "player_ids": doc,
        },
    }


@router.patch(
    path="/add_player",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def add_player(
    activity_records_id: str,
    player_ids: List[List[str]],
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    recurring: Optional[bool] = False,
    credit_refund_amount: Optional[List[Optional[schemas.CreditRefundAmount]]] = [
        schemas.CreditRefundAmount(
            **schemas.CreditRefundAmount.Config.schema_extra["example"]
        )
    ],
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Add player to an activity.

    Args:
        activity_records_id: str
        player_ids: List[List[str]]
        recurring: bool
    """
    await utils.user_auth(club_id, user)
    out = await internal.add_player_to_activity_db(
        activity_records_id, player_ids, club_id, recurring, credit_refund_amount, user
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


# ------------------- #
#        Staff        #
# ------------------- #
@router.get(
    path="/staffs",
    response_model=schemas.GetStaffNames,
    status_code=status.HTTP_200_OK,
)
async def get_authorized_staffs_list(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
):
    """Get all staffs of the club with access permission.

    Args:
        club_id (str)

    Returns:
        schemas.GetStaffNames
    """
    return {
        "staffs": await internal.get_authorized_staffs_db(
            club_id=club_id, permission="booking"
        )
    }


# -------------------- #
#        Player        #
# -------------------- #
@router.get(
    path="/user_info",
    response_model=schemas.UserInfo,
    status_code=status.HTTP_200_OK,
)
async def get_user(
    user_id: str = Query(example="cUwY90XRW0XLT4Dc5BJzEmqycUH3"),
):
    """Get player info given player id.

    Args:
        player_id (str)

    Returns:
        schemas.PlayerInfo
    """

    return await database.get_users_id_name_photo(user_id)


@router.get(
    path="/notification_count",
    response_model=Dict,
    status_code=status.HTTP_200_OK,
)
async def get_calender_notification_info(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    start_datetime: int = Query(example=1696118400000),
    end_datetime: int = Query(example=1698796800000),
):
    """Router: Get calender notification count.

    Args:
        club_id: str,
        start_datetime: int,
        end_datetime: int

    Returns:
        {
            Match: "",
            Training: "",
        }
    """
    return await internal.get_calender_notification_info_db(
        club_id, start_datetime, end_datetime
    )


@router.get(
    path="/participant_list",
    response_model=List[schemas.ActivityParticipants],
    status_code=status.HTTP_200_OK,
)
async def get_participants_list(
    activity_records_id: str,
    # activity_type: ACTIVITY_TYPE,
):
    """Router: Get participant_list player info of an activity.

    Args:
        activity_records_id: str
        # activity_type: ACTIVITY_TYPE

    Returns:
        List[schemas.ActivityParticipants]
    """

    return await internal.get_activity_participants(activity_records_id)


@router.get(
    path="/request_list",
    response_model=List[schemas.ActivityParticipants],
    status_code=status.HTTP_200_OK,
)
async def get_request_list(
    activity_records_id: str,
    # activity_type: ACTIVITY_TYPE,
):
    """Router: Get request_list player info of an activity.

    Args:
        activity_records_id: str
        # activity_type: ACTIVITY_TYPE

    Returns:
        List[schemas.ActivityParticipants]
    """

    return await internal.get_activity_request_list(activity_records_id)


@router.get(
    path="/waiting_list",
    response_model=List[schemas.ActivityParticipants],
    status_code=status.HTTP_200_OK,
)
async def get_waiting_list(
    activity_records_id: str,
    # activity_type: ACTIVITY_TYPE,
):
    """Router: Get waiting_list player info of an activity.

    Args:
        activity_records_id: str
        # activity_type: ACTIVITY_TYPE

    Returns:
        List[schemas.ActivityParticipants]
    """

    return await internal.get_activity_waiting_list(activity_records_id)


@router.get(
    path="/share",
    response_model=schemas.ShareActivity,
    status_code=status.HTTP_200_OK,
)
async def share_activity_details(
    activity_record_id: str,
):
    """Router: Get share activity details.

    Args:
        activity_records_id: str

    Returns:
        schemas.ShareActivity
    """

    return await internal.share_activity_db(activity_record_id)


@router.patch(
    path="/update_join_request",
    response_model=schemas.CUDResponse,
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
        activity_joins_id: str
        req: str = "PENDING", "ACCEPTED" or "REJECTED"
    """
    await utils.user_auth(club_id, user)
    players_list = await internal.update_join_request_db(activity_joins_id, req)
    if not players_list:
        utils.raise_exception(
            message=f"Activity joins not Found with id: {activity_joins_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Task performed successfully",
        "detail": {"players": players_list},
    }


@router.patch(
    path="/update_participant",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_200_OK,
)
async def update_participant(
    request_body: schemas.UpdateActivityJoins,
    activity_join_id: str = Query(example="64a49dde6fa3ac639290759a"),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update a participant when arrived.

    Args:\n
        request_body: schemas.UpdateActivityJoins,\n
        activity_join_id: str,\n
        club_id: str,\n
    """
    await utils.user_auth(club_id, user)

    update, receipt_url = await internal.update_participant_internal(
        activity_join_id,
        club_id,
        request_body.dict(exclude_none=True),
        user,
    )

    return {
        "status_code": status.HTTP_200_OK,
        "success": update,
        "message": "Updated participant successfully.",
        "detail": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "offline_receipt_url": receipt_url,
        },
    }


@router.patch(
    path="/lock_slot",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def lock_slot(
    activity_records_id: str,
    names: List[List[str]],
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Lock a slot for a team/player.

    Args:
        activity_records_id: str
        names: List[str]
    """
    await utils.user_auth(club_id, user)
    out = await internal.lock_slot_db(activity_records_id, names, None)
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


# This endpoint will be deprecated in the future
@router.get(
    path="/training",
    response_model=List[schemas.GetActivityFilter],
    status_code=status.HTTP_200_OK,
)
async def get_all_activities_filter(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    start: Optional[int] = Query(default=None, example="1708387200000"),
    end: Optional[int] = Query(default=None, example="1708646399000"),
    coach_id: Optional[str] = Query(default=None, example="64d4aa29c68a4908db2d9978"),
    activity_type: ACTIVITY_TYPE = Query(example="Training"),
    limit: int = Query(
        default=0,
        example=20,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=0,
        ge=-1,
    ),
):
    """Router: Get training activities with coach_id.

    Args:
        club_id: str
        start_datetime: Optional[int]
        end_datetime: Optional[int]
        coach_id: Optional[str]

    Returns:
        List[schemas.GetCoachActivity]
    """
    return await internal.get_all_activities_filter_internal(
        club_id, start, end, coach_id, activity_type, limit, skip
    )


@router.get(
    path="/filtered_activities",
    response_model=schemas.GetFilteredActivites,
    status_code=status.HTTP_200_OK,
)
async def get_all_activities_filter_v2(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    start: Optional[int] = Query(default=None, example="1708387200000"),
    end: Optional[int] = Query(default=None, example="1708646399000"),
    coach_id: Optional[str] = Query(default=None, example="64d4aa29c68a4908db2d9978"),
    activity_type: ACTIVITY_TYPE = Query(example="Training"),
    limit: int = Query(
        default=0,
        example=20,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=0,
    ),
):
    """Router: Get training activities with coach_id.

    Args:
        club_id: str
        start_datetime: Optional[int]
        end_datetime: Optional[int]
        coach_id: Optional[str]

    Returns:
        List[schemas.GetCoachActivity]
    """
    return await internal.get_all_activities_filter_v2_internal(
        club_id, activity_type, start, end, coach_id, limit, skip
    )


@router.get(
    path="/template",
    response_model=List[schemas.BookTemplate],
    status_code=status.HTTP_200_OK,
)
async def get_all_templates(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    activity_type: Optional[ACTIVITY_TYPE] = None,
    limit: int = Query(
        default=0,
        example=DEFAULT_LIMIT,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=DEFAULT_LIMIT,
        ge=0,
    ),
):
    """Router: Get all activity templates.

    Args:
        club_id: str
        activity_type: str/None,
    """

    return await database.get_all_templates(club_id, activity_type, limit, skip)


@router.post(
    path="/template/save",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def save_a_templates(
    request_body: schemas.BookTemplate = Body(
        ..., examples=schemas.BookTemplate.Config.schema_extra["examples"]
    ),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Save a template.

    Args:
        club_id: str
        activity_type: str/None,
    """

    await utils.user_auth(request_body.club_id, user)

    _ = await database.add_a_template(request_body.dict(exclude_none=True))

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Created template: {request_body.name}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.delete(
    path="/template/delete",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_a_template(
    template_id: str = Query(example="65d6f1e4e2e16da240fca331"),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Delete a template.

    Args:
        name: str
    """

    await utils.user_auth(club_id, user)

    out = await database.delete_a_template(template_id, club_id)

    return {
        "status_code": status.HTTP_200_OK,
        "success": int(out.modified_count) > 0,
        "message": "Template deleted.",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.get(
    path="/combined_receipt_url",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def generate_combined_url(
    activity_record_id: str = Query(example="65d6f1e4e2e16da240fca331"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Delete a template.

    Args:
        activity_record_id: activity record identifier
        user: check club staff and club
    """

    activity_record = await database.get_activity_record_info_db(activity_record_id)
    if not activity_record:
        utils.raise_exception(
            message=f"No activity exist with id: {activity_record_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    combined_receipt_url = (
        await internal.generate_combined_receipt_for_activity_records(
            activity_record_id, activity_record
        )
    )

    if not combined_receipt_url:
        utils.raise_exception(
            message=f"No activity payment exist for activity: {activity_record_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Receipt generated",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "combined_receipt_url": combined_receipt_url,
        },
    }


@router.post(
    path="/check_overlap_portal",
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
):
    return await internal.check_for_overlaps(club_id, request_body.dict())
