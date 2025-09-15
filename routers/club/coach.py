from fastapi import APIRouter, Depends, status

import schemas
import utils
from internal import (
    add_coach_in_db,
    get_a_coach_from_db,
    get_all_coaches_from_db,
    get_current_user,
    remove_coach_from_db,
    staff_check_for_my_club,
    update_coach_in_db,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


# @router.get(path="/all", response_model=List[schemas.GetCoach], status_code=status.HTTP_200_OK)
@router.get(path="/", status_code=status.HTTP_200_OK)
async def get_all_coaches(club_id, user=Depends(get_current_user)):
    # print(f"Custome Claims: {custom_claims}")
    return await get_all_coaches_from_db(club_id)


@router.get(path="/crud", response_model=schemas.Coach, status_code=status.HTTP_200_OK)
async def get_a_coach(coach_id: str, user=Depends(get_current_user)):
    coach = await get_a_coach_from_db(coach_id)

    if coach is None:
        utils.raise_exception(
            message=f"Coach Not Found with id: {coach_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return coach


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_coach(request_body: schemas.Coach, user=Depends(staff_check_for_my_club)):
    current_user_uid = user[0]
    user_type = user[1]["user_type"]

    await utils.user_auth(request_body.club_id, user)

    coach = await add_coach_in_db(request_body)
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Coach created successfully. ID: {coach.inserted_id}",
        "user": {
            "_id": current_user_uid,
            "user_type": user_type,
            "coach_id": str(coach.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_coach(
    coach_id: str,
    request_body: schemas.UpdateCoach,
    user=Depends(staff_check_for_my_club),
):
    coach = await update_coach_in_db(coach_id, request_body)
    if coach is None:
        utils.raise_exception(
            message=f"Coach Not Found with id: {coach_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Coach updated successfully for coach_id: {coach['_id']}",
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
async def delete_coach(coach_id: str, user=Depends(staff_check_for_my_club)):
    coach = await remove_coach_from_db(coach_id)
    if coach is None:
        utils.raise_exception(
            message=f"Coach Not Found with id: {coach_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Coach deleted successfully for coach_id: {coach['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }
