from typing import List

from fastapi import APIRouter, Depends, Query, status

import database
import internal
import schemas
import utils
from internal.authentication.role_check import staff_check_for_my_club
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


# Endpoint to retrieve all credit packages information
@router.get(
    path="/",
    response_model=List[schemas.GetCreditPackage],
    status_code=status.HTTP_200_OK,
)
async def get_all_credit_packages_info(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    # user=Depends(allow_all_users_for_booking),
):
    """
    Retrieve information about all credit packages available in a club.

    Args:
        club_id (str): The identifier of the club.

    Returns:
        List[schemas.CreditPackage]: List of credit package information.
    """
    parent_club_id = await internal.get_credit_hierachy_club_ids(club_id)
    credit_packages = []
    for item in [club_id, parent_club_id]:
        credit_packages.extend(await database.get_all_credit_packages_db(club_id=item))
    for item in credit_packages:
        item["club_info"] = await database.get_club_id_name_photo_db(item["club_id"])

    return credit_packages


# Endpoint to retrieve information about a specific credit package
@router.get(
    path="/crud",
    response_model=schemas.GetCreditPackage,
    status_code=status.HTTP_200_OK,
)
async def get_credit_package_info(
    credit_package_id: str = Query(example="655b69fc3c67bc715d55302a"),
    # club_id: str,
    # user=Depends(allow_all_users_for_booking),
):
    """
    Retrieve information about a specific credit package.

    Args:
        credit_package_id (str): The identifier of the credit package.
        club_id (str): The identifier of the club.

    Returns:
        schemas.CreditPackage: Credit package information.
    """

    credit_package = await database.get_credit_package_db(credit_package_id)

    if credit_package is None:
        utils.raise_exception(
            message="Credit Package not found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    credit_package["club_info"] = await database.get_club_id_name_photo_db(
        credit_package["club_id"]
    )
    return credit_package


# Endpoint to create a new credit package
@router.post(
    path="/crud",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_credit_package(
    request_body: schemas.CreateCreditPackage,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(staff_check_for_my_club),
):
    """
    Create a new credit package for a club.

    Args:
        request_body (schemas.CreateCreditPackage): CreateCreditPackage Schema
        club_id (str): The identifier of the club.
        user: Authorization check for club / staff.

    Returns:
        dict: A response indicating the successful creation of the credit package.
    """

    await utils.user_auth(club_id, user)

    parent_club_info = await internal.get_parent_club_info_from_child_club_id(club_id)

    if not parent_club_info["allow_child_credits"]:
        utils.raise_exception(
            message="This club is not allowed to manage credits",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    credit_package_dict = request_body.dict()
    credit_package_dict["club_id"] = club_id

    inserted_credit_package = await database.create_credit_package_db(
        credit_package_dict
    )

    if not inserted_credit_package:
        utils.raise_exception(
            message="Failed to create credit package",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Credit Package Created Successfully",
        "detail": {
            "credit_package_id": str(inserted_credit_package.inserted_id),
        },
    }


# Endpoint to update an existing credit package
@router.patch(
    path="/crud",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_200_OK,
)
async def update_credit_package(
    request_body: schemas.UpdateCreditPackage,
    credit_package_id: str = Query(example="655b69fc3c67bc715d55302a"),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(staff_check_for_my_club),
):
    """
    Update an existing credit package for a club.

    Args:
        credit_package_id (str): The identifier of the credit package to be updated.
        club_id (str): The identifier of the club.
        request_body: Dictionary containing the updated credit package information.
        user: Authorization check for club / staff.

    Returns:
        dict: A response indicating the successful update of the credit package.
    """

    await utils.user_auth(club_id, user)

    parent_club_info = await internal.get_parent_club_info_from_child_club_id(club_id)

    if not parent_club_info["allow_child_credits"]:
        utils.raise_exception(
            message="This club is not allowed to manage credits",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    updated_credit_package = await database.update_credit_package_db(
        credit_package_id,
        request_body.dict(exclude_none=True),
    )

    if updated_credit_package.matched_count == 0:
        utils.raise_exception(
            message="Failed to update credit package",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Credit Package Updated Successfully",
        "detail": {
            "credit_package_id": credit_package_id,
            # "update_result": str(updated_credit_package.raw_result)",
        },
    }


# Endpoint to delete an existing credit package
@router.delete(
    path="/crud",
    response_model=schemas.CUDResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_credit_package(
    credit_package_id: str = Query(example="655b69fc3c67bc715d55302a"),
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(staff_check_for_my_club),
):
    """
    Delete a credit package associated with a club.

    Args:
        credit_package_id (str): Identifier of the credit package to be deleted.
        club_id (str): Identifier of the club where the credit package belongs.
        user: Authorization check for club / staff.

    Returns:
        dict: A response indicating the successful deletion of the credit package.
    """

    await utils.user_auth(club_id, user)

    parent_club_info = await internal.get_parent_club_info_from_child_club_id(club_id)

    if not parent_club_info["allow_child_credits"]:
        utils.raise_exception(
            message="This club is not allowed to manage credits",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    deleted_credit_package = await database.delete_credit_package_db(credit_package_id)

    if deleted_credit_package.matched_count == 0:
        utils.raise_exception(
            message="Failed to delete credit package",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": "Credit Package Deleted Successfully",
        "detail": {
            "credit_package_id": credit_package_id,
        },
    }
