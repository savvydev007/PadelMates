from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query, status

import database
import internal
import schemas
import time
import utils
from CONSTANTS import DEFAULT_MAX_LIMIT, ActionMessages
from internal.authentication.role_check import staff_check_for_my_club
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=List[schemas.GetClubCredits],
    status_code=status.HTTP_200_OK,
)
async def get_all_credits_info_of_club(
    club_id: str = Query(default=None, example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    player_id: str = Query(default=None, example="05PwM6GG18TNqfnHZaGNzrwjplk2"),
    show_expired: bool = False,
    show_removed: bool = False,
    limit: int = Query(
        default=0,
        example=0,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=0,
        ge=0,
    ),
):
    """
    Retrieve information about all credits available.

    Returns:
       List of credit information.
    """

    if not club_id and not player_id:
        utils.raise_exception(
            message="club_id or player_id must be provided",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    (club_ids, is_parent) = await internal.get_hierachy_club_ids(club_id)

    return await database.get_all_credits_info_of_club_db(
        club_ids=club_ids,
        player_id=player_id,
        is_parent=is_parent,
        show_expired=show_expired,
        show_removed=show_removed,
        limit=limit,
        skip=skip,
    )


@router.get(
    path="/by_package",
    response_model=List[schemas.GetClubCredits],
    status_code=status.HTTP_200_OK,
)
async def get_credit_docs_of_credit_package(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    credit_package_id: str = Query(example="655c552e5e47e451b962dbf0"),
    show_expired: bool = False,
    show_removed: bool = False,
    limit: int = Query(
        default=0,
        example=0,
        ge=0,
        le=DEFAULT_MAX_LIMIT,
    ),
    skip: int = Query(
        default=0,
        description="Skip the n limit results to get the next n results",
        example=0,
        ge=0,
    ),
):
    """
    Retrieve credit documents based on the credit package ID and specified filters.

    Parameters:
    - club_id (str): The ID of the club.
    - credit_package_id (str): The ID of the credit package.
    - show_expired (bool): Flag to indicate whether to include expired credits.
    - show_removed (bool): Flag to indicate whether to include removed credits.
    - limit (Optional[int]): Maximum number of documents to retrieve.
    - skip (Optional[int]): Number of documents to skip from the beginning.

    Returns:
    - List[schemas.GetCreditsByPackage]: A list of credit documents that match the specified criteria.
    """

    # Retrieve club credits based on credit package ID and provided filters
    return await database.get_club_credits_from_credit_package_id_db(
        club_id=club_id,
        credit_package_id=credit_package_id,
        show_expired=show_expired,
        show_removed=show_removed,
        limit=limit,
        skip=skip,
    )


@router.get(
    path="/crud",
    response_model=schemas.GetClubCredits,
    status_code=status.HTTP_200_OK,
)
async def get_credits_info(
    credits_id: str = Query(example="85d456b9a504849ba64dfa54"),
):
    """
    Retrieve information about a specific credit.

    Args:
        credits_id (str): The identifier of the credits.
        club_id (str): The identifier of the club.

    Returns:
        schemas.GetClubCredits: Credits information.
    """

    credits_doc = await database.get_credits_info_db(credits_id=credits_id)

    if credits_doc is None:
        utils.raise_exception(
            message=f"Credits not found for id: {credits_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return credits_doc


@router.post(
    path="/crud",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_club_credits(
    request_body: schemas.CreateClubCredits,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(staff_check_for_my_club),
):
    """
    Create a new club credits info by adding the credits to the player.

    Args:
        request_body (schemas.CreateClubCredits): CreateClubCredits Schema
        club_id (str): The identifier of the club.
        user: Authorization check for club / staff.

    Returns:
        dict: A response indicating the successful creation.
    """

    await utils.user_auth(club_id, user)
    parent_club_info = await internal.get_parent_club_info_from_child_club_id(club_id)

    if not parent_club_info["allow_child_credits"]:
        utils.raise_exception(
            message="This club is not allowed to manage credits",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    current_time = int(time.time() * 1000)
    if request_body.expire_at < current_time:
        utils.raise_exception(
            message="It's not allowed to add credits with past date",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    club_credits = schemas.ClubCredits(
        club_id=club_id,
        player_id=request_body.player_id,
        type="CLUB_CREDITS",
        expire_at=utils.ms_to_UTC(request_body.expire_at),
        remaining_credits=request_body.credits,
        purchased_credits=request_body.credits,
        note=request_body.note,
        allow_usage_in_child_clubs=request_body.allow_usage_in_child_clubs,
    )

    inserted_credits = await database.create_club_credits_db(
        club_credits_dict=club_credits.dict()
    )

    if not inserted_credits:
        utils.raise_exception(
            message="Failed to create club credits",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    user_details = await database.get_user_info_for_event_db(
        user_id=user[0], user_type=user[1]["user_type"]
    )
    impacted_users_detail = await database.get_user_info_for_event_db(
        user_id=request_body.player_id, user_type="PLAYER"
    )
    event_log = schemas.INSERTEventLog(
        club_id=club_id,
        event_type="CREDIT_ADDED",
        source_title="ADD CREDIT",
        source_id=str(inserted_credits.inserted_id),
        source_type="Credit",
        user_type=user[1]["user_type"],
        user_mongo_id=user_details["user_mongo_id"],
        user_firebase_id=user[0],
        user_email=user_details.get("user_email"),
        user_phone=user_details.get("user_phone"),
        user_name=user_details.get("user_name"),
        user_photo=user_details.get("user_photo"),
        impacted_users_detail=[
            {
                "user_type": "PLAYER",
                "user_mongo_id": impacted_users_detail.get("user_mongo_id"),
                "user_firebase_id": impacted_users_detail.get("user_firebase_id"),
                "user_email": impacted_users_detail.get("user_email"),
                "user_phone": impacted_users_detail.get("user_phone"),
                "user_name": impacted_users_detail.get("user_name"),
                "user_photo": impacted_users_detail.get("user_photo"),
            }
        ],
        description="Credits added by the club",
    ).dict(exclude_none=True)

    await database.create_event_logs_db(event_logs_doc=event_log)

    # Create integration request
    try:
        credit_info = await database.get_credits_info_db(
            credits_id=str(inserted_credits.inserted_id)
        )
        database.create_integration_requests_database(
            integration_data=schemas.CreateIntegrationRequest(
                action=ActionMessages.PLAYER_CREDIT_CREATE.value,
                status="pending",
                clubId=club_id,
                additionalInfo={"player": credit_info, "user": user_details},
            )
        )
    except Exception as e:
        utils.raise_non_http_exception(e)

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Credits added Successfully",
        "detail": {
            "credits_id": str(inserted_credits.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_200_OK,
)
async def update_credits_info(
    request_body: schemas.UpdateClubCredits,
    credits_id: str = Query(example="65bb3ef183c54f038063fa55"),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(staff_check_for_my_club),
):
    """
    Update an existing credits info for a club.

    Args:
        credits_id (str): The identifier of the credits document to be updated.
        club_id (str): The identifier of the club.
        request_body: Dictionary containing the updated credits information.
        user: Authorization check for club / staff.

    Returns:
        dict: A response indicating the successful update of the credits.
    """

    await utils.user_auth(club_id, user)
    parent_club_info = await internal.get_parent_club_info_from_child_club_id(club_id)

    if not parent_club_info["allow_child_credits"]:
        utils.raise_exception(
            message="This club is not allowed to manage credits",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    credit_info = await database.get_credits_info_db(credits_id)
    if not credit_info:
        utils.raise_exception(
            message="Credit info not found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    request_body_data: Dict[str, Any] = {}
    if request_body.expire_at:
        current_time = int(time.time() * 1000)
        if request_body.expire_at < current_time:
            utils.raise_exception(
                message="It's not allowed to add credits with past date",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        request_body_data["expire_at"] = utils.ms_to_UTC(request_body.expire_at)

    current_remaining_credit = float(credit_info.get("remaining_credits", 0))

    if request_body.set_credits:
        request_body.increment_credits = (
            request_body.set_credits - current_remaining_credit
        )

    if request_body.increment_credits:
        request_body_data["increment_credits"] = request_body.increment_credits

    if request_body.note:
        request_body_data["note"] = request_body.note

    if request_body.allow_usage_in_child_clubs is not None:
        request_body_data[
            "allow_usage_in_child_clubs"
        ] = request_body.allow_usage_in_child_clubs

    updated_credits = await database.update_club_credits_db(
        credits_id=credits_id, credits_info_dict=request_body_data
    )
    if not updated_credits:
        utils.raise_exception(
            message="Failed to update credits info",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    user_details = await database.get_user_info_for_event_db(
        user_id=user[0], user_type=user[1]["user_type"]
    )
    impacted_users_detail = await database.get_user_info_for_event_db(
        user_id=updated_credits.get("player_id"), user_type="PLAYER"
    )

    event_log = schemas.INSERTEventLog(
        club_id=club_id,
        event_type="CREDIT_UPDATED",
        source_title="UPDATE CREDIT",
        source_id=credits_id,
        source_type="Credit",
        user_type=user[1]["user_type"],
        user_mongo_id=user_details["user_mongo_id"],
        user_firebase_id=user[0],
        user_email=user_details.get("user_email"),
        user_phone=user_details.get("user_phone"),
        user_name=user_details.get("user_name"),
        user_photo=user_details.get("user_photo"),
        impacted_users_detail=[
            {
                "user_type": "PLAYER",
                "user_mongo_id": impacted_users_detail.get("user_mongo_id"),
                "user_firebase_id": impacted_users_detail.get("user_firebase_id"),
                "user_email": impacted_users_detail.get("user_email"),
                "user_phone": impacted_users_detail.get("user_phone"),
                "user_name": impacted_users_detail.get("user_name"),
                "user_photo": impacted_users_detail.get("user_photo"),
            }
        ],
        description="Credits updated by the club",
    ).dict(exclude_none=True)

    await database.create_event_logs_db(event_logs_doc=event_log)

    try:
        # Create integration request
        database.create_integration_requests_database(
            integration_data=schemas.CreateIntegrationRequest(
                action=ActionMessages.PLAYER_CREDIT_UPDATE.value,
                status="pending",
                clubId=club_id,
                additionalInfo={"player": updated_credits, "user": user_details},
            )
        )
    except Exception as e:
        utils.raise_non_http_exception(e)

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Credits info updated successfully",
        "detail": {"credits_id": credits_id},
    }


@router.delete(
    path="/crud",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_credits(
    credits_id: str = Query(example="65b88cc33d9a7fc970479bc9"),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(staff_check_for_my_club),
):
    """
    Delete a credits document associated with a club.

    Args:
        credits_id (str): Identifier of the credits document to be deleted.
        club_id (str): Identifier of the club.
        user: Authorization check for club / staff.

    Returns:
        dict: A response indicating the successful deletion of the credits.
    """

    await utils.user_auth(club_id, user)
    parent_club_info = await internal.get_parent_club_info_from_child_club_id(club_id)

    if not parent_club_info["allow_child_credits"]:
        utils.raise_exception(
            message="This club is not allowed to manage credits",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Update club_credits document to mark it as removed
    deleted_credits = await database.delete_credits_db(club_id, credits_id)

    if not deleted_credits:
        utils.raise_exception(
            message="Failed to delete credits document",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    user_details = await database.get_user_info_for_event_db(
        user_id=user[0], user_type=user[1]["user_type"]
    )
    impacted_users_detail = await database.get_user_info_for_event_db(
        user_id=deleted_credits["player_id"], user_type="PLAYER"
    )
    event_log = schemas.INSERTEventLog(
        club_id=club_id,
        event_type="CREDIT_DELETED",
        source_title="DELETE CREDIT",
        source_id=credits_id,
        source_type="Credit",
        user_type=user[1]["user_type"],
        user_mongo_id=user_details["user_mongo_id"],
        user_firebase_id=user[0],
        user_email=user_details.get("user_email"),
        user_phone=user_details.get("user_phone"),
        user_name=user_details.get("user_name"),
        user_photo=user_details.get("user_photo"),
        impacted_users_detail=[
            {
                "user_type": "PLAYER",
                "user_mongo_id": impacted_users_detail.get("user_mongo_id"),
                "user_firebase_id": impacted_users_detail.get("user_firebase_id"),
                "user_email": impacted_users_detail.get("user_email"),
                "user_phone": impacted_users_detail.get("user_phone"),
                "user_name": impacted_users_detail.get("user_name"),
                "user_photo": impacted_users_detail.get("user_photo"),
            }
        ],
        description="Credits deleted by the club",
    ).dict(exclude_none=True)

    await database.create_event_logs_db(event_logs_doc=event_log)

    try:
        # Create integration request
        database.create_integration_requests_database(
            integration_data=schemas.CreateIntegrationRequest(
                action=ActionMessages.PLAYER_CREDIT_DELETE.value,
                status="pending",
                clubId=club_id,
                additionalInfo={"player": deleted_credits, "user": user_details},
            )
        )
    except Exception as e:
        utils.raise_non_http_exception(e)

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Credits deleted successfully",
        "detail": {
            "credits_id": credits_id,
        },
    }
