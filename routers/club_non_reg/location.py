from typing import List

from fastapi import APIRouter, status

import database
import schemas
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=List[schemas.GETNonRegClubLocations],
    status_code=status.HTTP_200_OK,
)
async def get_non_reg_club_locations():
    return await database.get_all_non_reg_club_locations_db()
