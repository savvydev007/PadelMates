from fastapi import APIRouter, Depends, Query, status

import internal
import schemas
import utils
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=schemas.GetFrontendDescriptions,
    status_code=status.HTTP_200_OK,
)
async def get_all_descriptions(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
):
    """Get all description name and id. (Training, Tournament)

    Args:
        club_id: str
        activity: str

    Returns:
        JSONResponse: schemas.POSTResponse / schemas.GlobalExceptionResponse
    """
    return {"descriptions": await internal.get_all_description_db(club_id)}


@router.get(
    path="/crud",
    response_model=schemas.GetFrontendDescription,
    status_code=status.HTTP_200_OK,
)
async def get_description(description_id):
    """Router: Get a description.

    Args:
        description_id (str) : ID of description.

    Returns:
        JSONResponse: str
    """
    return await internal.get_description_db(description_id)


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_a_description(
    request_body: schemas.PostFrontendDescription,
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.staff_check_for_my_club),
):
    """Router: Create a description.

    Args:
        request_body: schemas.Description

    Returns:
        JSONResponse: schemas.POSTResponse / schemas.GlobalExceptionResponse
    """

    await utils.user_auth(club_id, user)
    inserted_desc = await internal.create_description_db(club_id, request_body)
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Created a description for {request_body.activity_type}.",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "club_id": club_id,
            "description_id": inserted_desc.inserted_id,
        },
    }


@router.delete(
    path="/crud", response_model=schemas.POSTResponse, status_code=status.HTTP_200_OK
)
async def delete_a_description(
    description_id,
    user=Depends(internal.staff_check_for_my_club),
):
    """Router: Delete a description.

    Args:
        description_id (str) : ID of description.

    Returns:
        POSTResponse: Json response
    """
    description_info = await internal.get_description_db(description_id)
    await utils.user_auth(description_info.get("club_id"), user)
    await internal.delete_a_description_db(description_id)
    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Deleted a description with ID: {description_id}.",
        "user": {
            "club_id": user[0],
            "user_type": user[1]["user_type"],
            "description_id": description_id,
        },
    }
