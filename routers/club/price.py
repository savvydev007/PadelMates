from typing import List

from fastapi import APIRouter, Depends, Query, status

import schemas
import utils
from internal import (
    add_multiple_prices_in_db,
    add_price_in_db,
    get_a_price_from_db,
    get_all_prices_from_db,
    get_current_user,
    get_multiple_prices_from_db,
    remove_price_from_db,
    staff_check_for_my_club,
    update_multiple_price_in_db,
    update_price_in_db,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/", response_model=List[schemas.Price], status_code=status.HTTP_200_OK
)
async def get_all_prices_from_a_pricelist(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    price_list_id: str = Query(example="64259f88811c4cb5dc275390"),
    user=Depends(get_current_user),
):
    return await get_all_prices_from_db(club_id=club_id, price_list_id=price_list_id)


@router.get(
    deprecated=True,
    path="/crud",
    response_model=schemas.Price,
    status_code=status.HTTP_200_OK,
)
async def get_a_price(price_id: str, user=Depends(get_current_user)):
    price = await get_a_price_from_db(price_id)

    if price is None:
        utils.raise_exception(
            message=f"Price Not Found with id: {price_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return price


@router.post(
    deprecated=True,
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_price(request_body: schemas.Price, user=Depends(staff_check_for_my_club)):
    await utils.user_auth(request_body.club_id, user)

    price = await add_price_in_db(request_body)
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Price created successfully. ID: {price.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "price_id": str(price.inserted_id),
        },
    }


@router.patch(
    deprecated=True,
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_price(
    price_id: str,
    request_body: schemas.UpdatePrice,
    user=Depends(staff_check_for_my_club),
):
    price = await update_price_in_db(price_id, request_body)
    if price is None:
        utils.raise_exception(
            message=f"Price Not Found with id: {price_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Price updated successfully for price_id: {price['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.delete(
    deprecated=True,
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_price(price_id: str, user=Depends(staff_check_for_my_club)):
    price = await remove_price_from_db(price_id)
    if price is None:
        utils.raise_exception(
            message=f"Price Not Found with id: {price_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Price deleted successfully for price_id: {price['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.get(
    path="/multiple_prices",
    response_model=schemas.GetMultiplePriceFrontend,
    status_code=status.HTTP_200_OK,
)
async def get_multiple_prices_from_a_pricelist(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    price_list_id: str = Query(example="64259f88811c4cb5dc275390"),
    current_user_uid: str = Depends(get_current_user),
):
    return {
        "club_id": club_id,
        "price_list_id": price_list_id,
        "prices": await get_multiple_prices_from_db(
            club_id=club_id, price_list_id=price_list_id
        ),
    }


@router.post(
    path="/multiple_prices",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_multiple_prices(
    request_body: schemas.MultiplePriceFrontend,
    user=Depends(staff_check_for_my_club),
):
    await utils.user_auth(request_body.club_id, user)

    price = await add_multiple_prices_in_db(request_body, user)
    inserted_price_ids = [str(_id) for _id in price.inserted_ids]

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Prices created successfully.",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "price_ids": inserted_price_ids,
        },
    }


@router.patch(
    path="/multiple_prices",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_multiple_prices(
    request_body: schemas.MultiplePriceFrontend,
    user=Depends(staff_check_for_my_club),
):
    await utils.user_auth(request_body.club_id, user)

    price_id_list = await update_multiple_price_in_db(request_body, user)
    if price_id_list is None:
        utils.raise_exception(
            message="Price or Prices Not Found with IDs in Request Body",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Price updated successfully for price_ids",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "price_ids": price_id_list,
        },
    }
