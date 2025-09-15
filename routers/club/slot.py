from fastapi import APIRouter, Body, Depends, Query, status

import schemas
import utils
from CONSTANTS import SLOT_ORIGIN
from internal import (
    add_slot_in_db,
    get_a_slot_from_db,
    get_all_slots_from_db,
    get_current_user,
    remove_slot_from_db,
    staff_check_for_my_club,
    update_slot_in_db,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


# @router.get(path="/all", response_model=List[schemas.GetSlot], status_code=status.HTTP_200_OK)
@router.get(path="/", status_code=status.HTTP_200_OK)
async def get_all_slots(
    origin: SLOT_ORIGIN,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    current_user_uid: str = Depends(get_current_user),
):
    return await get_all_slots_from_db(club_id, origin)


@router.get(path="/crud", response_model=schemas.Slot, status_code=status.HTTP_200_OK)
async def get_a_slot(slot_id: str, current_user_uid: str = Depends(get_current_user)):
    slot = await get_a_slot_from_db(slot_id)

    if slot is None:
        utils.raise_exception(
            message=f"Slot Not Found with id: {slot_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return slot


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_slot(
    request_body: schemas.Slot = Body(
        ..., examples=schemas.Slot.Config.schema_extra["examples"]
    ),
    user=Depends(staff_check_for_my_club),
):
    await utils.user_auth(request_body.club_id, user)

    slot = await add_slot_in_db(request_body)
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Slot created successfully. ID: {slot.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "slot_id": str(slot.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_slot(
    club_id: str,
    slot_id: str,
    request_body: schemas.UpdateSlot,
    user=Depends(staff_check_for_my_club),
):
    slot = await update_slot_in_db(club_id, slot_id, request_body)
    if slot is None:
        utils.raise_exception(
            message=f"Slot Not Found with id: {slot_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Slot updated successfully for slot_id: {slot['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.delete(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_slot(slot_id: str, user=Depends(staff_check_for_my_club)):
    slot = await remove_slot_from_db(slot_id)
    if slot is None:
        utils.raise_exception(
            message=f"Slot Not Found with id: {slot_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Slot deleted successfully for slot_id: {slot['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }
