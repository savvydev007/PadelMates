from typing import Dict, List, Union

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
async def book_a_tournament(
    request_body: schemas.BookTournament = Body(
        ..., examples=schemas.BookTournament.Config.schema_extra["examples"]
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Book a Tournament.

    Args:
        club_id (str) : ID of club.
        request_body: schemas.BookTournament

    Returns:
        JSONResponse: schemas.POSTResponse / schemas.GlobalExceptionResponse
    """

    try:
        await utils.user_auth(club_id, user)

        activity_tournament = request_body.dict()
        activity_tournament["created_by"] = user[0]

        # Remove any facility sent from front end
        court_list = await database.get_facility_court_ids_and_court_name(club_id)
        for court_item in court_list:
            activity_tournament["court_ids"] = [
                item
                for item in activity_tournament["court_ids"]
                if item != court_item["court_id"]
            ]
            request_body.dict()["court_ids"] = [
                item
                for item in request_body.dict()["court_ids"]
                if item != court_item["court_id"]
            ]

        # Get club name and image
        club_info = await database.get_club_name_photo_db(club_id=club_id)
        if not club_info:
            utils.raise_exception(
                message="Club not found.",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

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
        activity_tournament["min_level"] = updated_min_level
        request_body.max_level = updated_max_level
        activity_tournament["max_level"] = updated_max_level
        request_body.min_level = updated_min_level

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

        if request_body.recurrent.status is False:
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
                activity_tournament, club_id, expire_at, None
            )
            if activity_record is None:
                utils.raise_exception(
                    message="Time overlap with other activity.",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )

            await database.create_chatchannel_doc_db(
                chatchannels_doc={
                    "_id": ObjectId(activity_record.upserted_id),
                    "name": request_body.title,
                    "image": club_info.get("photo_url", ""),
                    "gameType": "tournament",
                    "chatType": "group",
                    "participants": participants,
                }
            )

            try:
                await internal.create_event_logs_from_activity_record_id(
                    club_id=club_id,
                    event_type="ACTIVITY_CREATE",
                    source_title=activity_tournament["title"],
                    activity_record_id=str(activity_record.upserted_id),
                    source_type=request_body.activity,
                    source_sub_type=request_body.tournament_type,
                    logged_in_user=user,
                    update_detail=None,
                    description=activity_tournament["title"],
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
                message=f"Time overlap: {booking['info']}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        activity_record_ids = booking["info"]["activity_id"]
        chatchannels_docs = [
            {
                "_id": ObjectId(activity_record_id),
                "name": request_body.title,
                "image": club_info.get("photo_url", ""),
                "gameType": "tournament",
                "chatType": "group",
                "participants": participants,
            }
            for activity_record_id in activity_record_ids
        ]
        await database.create_multiple_chatchannel_docs_db(
            chatchannels_docs=chatchannels_docs
        )

        return {
            "status_code": status.HTTP_201_CREATED,
            "success": True,
            "message": "Booked tournament successfully.",
            "user": {
                "club_id": club_id,
                "booked_by": user[0],
                "user_type": user[1]["user_type"],
                "book_id": [str(item) for item in booking["info"]["book_id"]],
                "activity_id": [str(item) for item in booking["info"]["activity_id"]],
            },
        }
    except Exception as e:
        print("\n\nException occurred:", e)
        utils.raise_exception(e=e)


@router.get(
    path="/crud",
    response_model=Union[schemas.GetBookTournament, schemas.GetBookedByPlayers],
    status_code=status.HTTP_200_OK,
)
async def get_tournament_info(activity_id):
    """Router: Get a Tournament.

    Args:
        activity_id (str) : ID of booking.

    Returns:
        Union[schemas.GetBookTournament, schemas.GetBookedByPlayers]
    """
    return await internal.get_booking_info_db(activity_id, activity="Tournament")


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_tournament_book_info(
    activity_records_id: str,
    request_body: schemas.UpdateBookTournament = Body(
        ..., examples=schemas.UpdateBookTournament.Config.schema_extra["examples"]
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update Club Membership for the given membership_id

    Args:
        club_id (str) : ID of club.
        request_body: schemas.BookTournament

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
            club_id, activity_records_id, request_body, user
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
    path="/get_all_available_courts",
    response_model=List[schemas.GetCourt],
    status_code=status.HTTP_200_OK,
)
async def get_all_available_courts(
    club_id: str, start_datetime: int, end_datetime: int
):
    """Router: Get all available courts.

    Args:
        activity_records_id (str) : ID of activity.
        start_datetime: int
        rnd_datetime: int

    Returns:
        List[schemas.Court]
    """

    return await internal.get_all_available_courts_db(
        club_id, start_datetime, end_datetime
    )


@router.get(
    path="/share",
    response_model=schemas.ShareTournament,
    status_code=status.HTTP_200_OK,
)
async def share_tournament_info(activity_records_id: str):
    """Router: Share a Tournament.

    Args:
        activity_records_id (str) : ID of activity.

    Returns:
        JSONResponse: schemas.ShareTournament
    """
    return await internal.share_tournament_db(activity_records_id)


@router.get(
    path="/schedule",
    response_model=schemas.ActivityHistory,
    status_code=status.HTTP_200_OK,
)
async def tournament_matchmaking(activity_records_id: str):
    """Router: Initialize or get matches.

    Args:
        activity_records_id (str) : ID of booking.

    Returns:
        JSONResponse: schemas.ActivityHistory
    """

    return await internal.tournament_matchmaking_helper(activity_records_id)


@router.patch(
    path="/update_score",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_score(
    activity_record_id: str,
    round_idx: int,
    match_idx: int,
    team_1_score: int,
    team_2_score: int,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update score.

    Args:
        activity_records_id: str
        round_idx: int
        match_idx: int
        team_1_score: int
        team_2_score: int

    """

    await utils.user_auth(club_id, user)
    winner = await internal.update_score_db(
        activity_record_id, round_idx, match_idx, team_1_score, team_2_score
    )
    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Updated score.",
        "user": {
            "winner": winner,
        },
    }


@router.patch(
    path="/update_court",
    response_model=str,
    status_code=status.HTTP_200_OK,
)
async def update_court(
    activity_record_id: str,
    round_idx: int,
    match_idx: int,
    court_id: str,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update score.

    Args:
        activity_records_id: str
        round_idx: int
        match_idx: int
        court_id: str

    """
    await utils.user_auth(club_id, user)
    return await internal.update_court_db(
        activity_record_id, round_idx, match_idx, court_id
    )


@router.get(
    path="/tournament_brackets",
    response_model=List[schemas.TournamentBracket],
    status_code=status.HTTP_200_OK,
)
async def get_tournament_brackets(activity_record_id: str):
    """Router: Get Tournament Brackets.

    Args:
        activity_records_id: str

    """

    return await internal.get_tournament_brackets_db(activity_record_id)


@router.patch(
    path="/create_new_round",
    response_model=str,
    status_code=status.HTTP_200_OK,
)
async def create_new_round(
    activity_record_id: str,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.allow_all_users_for_booking),
):
    """Router: Create new round for Mexicano and Team Mexicano.

    Args:
        activity_record_id: str
        round_idx: int

    Returns:
        str: ["Created", "Can only create round for Mexicano and Team Mexicano."]
    """
    # await utils.user_auth(club_id, user)
    return await internal.create_new_round_db(activity_record_id)


@router.get(
    deprecated=True,
    path="/get_participants_list",
    response_model=List[schemas.TournamentParticipants],
    status_code=status.HTTP_200_OK,
)
async def get_player_list(activity_record_id: str):
    """Router: Get all participants.

    Args:
        activity_record_id: str

    Returns:
        List[schemas.TournamentParticipants]
    """

    return await internal.get_player_list_tournament_db(activity_record_id)


@router.patch(
    deprecated=True,
    path="/update_participants_flag",
    response_model=None,
    status_code=status.HTTP_200_OK,
)
async def update_participants_flag(
    activity_record_id: str,
    here: bool = True,
    players: schemas.UpdateParticipantFlag = Body(
        ..., examples=schemas.UpdateParticipantFlag.Config.schema_extra["examples"]
    ),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Update a participants when arrived.

    Args:
        activity_record_id: str
        player_id: Union[str, List[str]] = ["A-1", "A-2"] or "A",
    """
    await utils.user_auth(club_id, user)
    await internal.update_participants_flag_db(
        activity_record_id, here, players.players
    )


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

    return await internal.get_wait_list_db(activity_record_id, "Tournament")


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

    return await internal.get_requests_list_db(activity_record_id, "Tournament")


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
        activity_joins_id: str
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
async def lock_slot_tournament(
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
    out = await internal.lock_slot_db(activity_records_id, names, "Tournament")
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


@router.patch(
    deprecated=True,
    path="/add_player",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def add_player_tournament(
    activity_records_id: str,
    player_ids: List[List[str]],
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Add player to a tournament.

    Args:
        activity_records_id: str
        player_id: List[List[str]]
        names: List[str]
    """
    await utils.user_auth(club_id, user)
    out = await internal.add_player_to_tournament_db(activity_records_id, player_ids)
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
    path="/invite_player",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def invite_player_tournament(
    activity_records_id: str,
    player_ids: List[List[str]],
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Add player to a tournament.

    Args:
        activity_records_id: str
        player_id: List[List[str]]
        names: List[str]
    """

    await utils.user_auth(club_id, user)
    player_invited = await internal.invite_player_to_tournament(
        activity_records_id, player_ids
    )
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": player_invited,
        "message": f"Players {[item for sublist in player_ids for item in sublist]} invited to tournament {activity_records_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "activity_joins_id": None,
        },
    }


@router.post(
    path="/send_notification",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def send_notification_tournament(
    activity_records_id: str,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    extra_notification: bool = False,
    user=Depends(internal.staff_check_for_booking),
):
    """Router: Send notifications to all followers.

    Args:
        activity_records_id: str
    """
    await utils.user_auth(club_id, user)
    message = await internal.send_notification_tournament_db(
        activity_records_id, club_id, extra_notification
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


@router.get(
    path="/notification_count",
    response_model=Dict,
    status_code=status.HTTP_200_OK,
)
async def get_tournament_notification_info(activity_record_id):
    """Router: Get Tournament notification count.

    Args:
        activity_id (str) : ID of booking.

    Returns:
        {
          "activity_record_id": str,
          "message": str
        }
    """
    return await internal.get_tournament_notification_info_db(activity_record_id)
