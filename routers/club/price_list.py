from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, Query, status

import schemas
import utils
from internal import (
    add_price_list_in_db,
    get_a_price_list_from_db,
    get_active_pricelist_from_db,
    get_all_price_lists_from_db,
    get_current_user,
    remove_price_list_from_db,
    staff_check_for_my_club,
    update_price_list_in_db,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/", response_model=List[schemas.GetPriceList], status_code=status.HTTP_200_OK
)
async def get_all_price_lists(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(get_current_user),
):
    return await get_all_price_lists_from_db(club_id)


@router.get(
    path="/crud", response_model=schemas.GetPriceList, status_code=status.HTTP_200_OK
)
async def get_a_price_list(
    price_list_id: str = Query(example="64259f88811c4cb5dc275390"),
    user=Depends(get_current_user),
):
    price_list = await get_a_price_list_from_db(price_list_id)

    if price_list is None:
        utils.raise_exception(
            message=f"Price List Not Found with id: {price_list_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return price_list


@router.get(
    path="/active",
    response_model=schemas.GetPriceList,
    status_code=status.HTTP_200_OK,
)
async def get_active_price_list(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    start_time: int = Query(example="1682899200000"),
    end_date: int = Query(example="1682899200000"),
    user=Depends(get_current_user),
):
    return await get_active_pricelist_from_db(club_id, start_time, end_date)


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_price_list(
    request_body: schemas.PriceList, user=Depends(staff_check_for_my_club)
):
    await utils.user_auth(request_body.club_id, user)

    price_list = await add_price_list_in_db(request_body, user)
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Price List created successfully. ID: {price_list.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "price_list_id": str(price_list.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_price_list(
    request_body: schemas.UpdatePriceList,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    price_list_id: str = Query(example="64259f88811c4cb5dc275390"),
    user=Depends(staff_check_for_my_club),
):

    price_list = await update_price_list_in_db(
        club_id, price_list_id, request_body, user
    )
    if price_list is None:
        utils.raise_exception(
            message=f"Price List Not Found with id: {price_list_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Price List updated successfully for price_list_id: {price_list['_id']}",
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
async def delete_price_list(price_list_id: str, user=Depends(staff_check_for_my_club)):
    price_list = await remove_price_list_from_db(price_list_id, user)
    if price_list is None:
        utils.raise_exception(
            message=f"Price List Not Found with id: {price_list_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Price List deleted successfully for price_list_id: {price_list['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }
