from typing import List, Optional

from fastapi import APIRouter, Depends, status

import schemas
from CONSTANTS import NEWS_TYPE
from internal import get_current_user
from internal.club.news import get_all_news_from_db
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="",
    response_model=List[Optional[schemas.GetNews]],
    status_code=status.HTTP_200_OK,
)
async def get_all_news(
    limit: Optional[int] = None,
    skip: Optional[int] = None,
    type: Optional[NEWS_TYPE] = None,
    user=Depends(get_current_user),
):
    return await get_all_news_from_db(limit, skip, type)
