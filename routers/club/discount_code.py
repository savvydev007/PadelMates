from fastapi import APIRouter, Depends, status

import schemas
import utils
from internal import (
    add_discount_code_in_db,
    check_a_discount_code_in_db,
    get_a_discount_code_from_db,
    get_all_discount_codes_from_db,
    get_current_user,
    remove_discount_code_from_db,
    staff_check_for_my_club,
    update_discount_code_in_db,
)
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    # response_model=List[schemas.GetDiscountCode],
    status_code=status.HTTP_200_OK,
)
async def get_all_discount_codes(club_id: str, user=Depends(get_current_user)):
    return await get_all_discount_codes_from_db(club_id)


@router.get(
    path="/crud",
    response_model=schemas.DiscountCode,
    status_code=status.HTTP_200_OK,
)
async def get_a_discount_code(discount_id: str, user=Depends(get_current_user)):
    discount_code = await get_a_discount_code_from_db(discount_id)

    if discount_code is None:
        utils.raise_exception(
            message=f"Discount Code Not Found with id: {discount_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return discount_code


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_discount_code(
    request_body: schemas.DiscountCode,
    user=Depends(staff_check_for_my_club),
):
    await utils.user_auth(request_body.club_id, user)

    discount_code = await add_discount_code_in_db(request_body)
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Discount Code created successfully. ID: {discount_code.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "discount_id": str(discount_code.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_discount_code(
    discount_id: str,
    request_body: schemas.UpdateDiscountCode,
    user=Depends(staff_check_for_my_club),
):
    discount_code = await update_discount_code_in_db(discount_id, request_body)
    if discount_code is None:
        utils.raise_exception(
            message=f"Discount Code Not Found with id: {discount_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Discount Code updated successfully for discount_id: {discount_code['_id']}",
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
async def delete_discount_code(
    discount_id: str,
    user=Depends(staff_check_for_my_club),
):
    discount_code = await remove_discount_code_from_db(discount_id)
    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Discount Code deleted successfully for discount_id: {discount_code['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.get(
    path="/check",
    response_model=schemas.CheckDiscountCode,
    status_code=status.HTTP_200_OK,
)
async def check_a_discount_code(
    club_id: str,
    code: str,
    current_user_uid: str = Depends(get_current_user),
):
    return await check_a_discount_code_in_db(club_id, code)
