from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query, status

import database
import schemas
import utils
from CONSTANTS import DEFAULT_LIMIT, DEFAULT_MAX_LIMIT, DEFAULT_SKIP
from internal.authentication.role_check import staff_check_for_my_club
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="", response_model=schemas.SearchResponse, status_code=status.HTTP_200_OK
)
async def search_club_data(
    club_id: str = Query(..., description="Club identifier"),
    query: str = Query(..., description="Search query"),
    limit: int = Query(default=5, ge=1, le=100, description="limit"),
    skip: int = Query(default=0, ge=0, description="skip"),
):
    try:
        club_data = await database.search_club_data_from_db(club_id, query, limit, skip)
        player_data = await database.search_player_by_name(club_id, query, limit, skip)

        club_data["players"] = player_data
        # Convert the processed result to SearchResponse object
        return club_data

    except Exception as e:
        return utils.raise_exception(e=e)
