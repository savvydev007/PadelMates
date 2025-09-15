from typing import Union

from fastapi import APIRouter, Depends, Query, status

import internal
import schemas
import utils
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=Union[schemas.ClubPermissions, schemas.Permissions],
    status_code=status.HTTP_200_OK,
)
# @router.get(path="/", status_code=status.HTTP_200_OK)
async def get_permission_of_user(
    user_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
    user=Depends(internal.get_current_user),
):
    try:
        custom_claims = user[1]

        if custom_claims is None:
            user_type = "players"

        elif custom_claims["user_type"] == "CLUB":
            user_type = "clubs"

        elif custom_claims["user_type"] == "STAFF":
            user_type = "staffs"

    except Exception as e:
        utils.raise_exception(e=e)

    return await internal.get_permission_of_user_from_db(
        user_id, user_type, custom_claims
    )
