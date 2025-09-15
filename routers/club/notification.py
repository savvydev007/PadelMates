from typing import List

from fastapi import APIRouter, Query, status

import schemas
from internal import send_multicast_notification, send_one_notification

router = APIRouter()


@router.post(
    path="/send_one_notification",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def send_a_notification(
    player_id: str = Query(example="B4uEFjXmoocZqcxiyq2gnQ9X3u72"),
    title: str = Query(example="Fret not for I am no bug!"),
    message: str = Query(example="I am but a mere 🕷️ from the web portal."),
):
    """
    Router for : Send notification to one registered player.

    Args:
       player_id: str (Firebase ID)
       title: str
       message: str

    Returns:
        schemas.POSTResponse
    """

    message = await send_one_notification(player_id, title, message)
    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": message,
        "user": {},
    }


@router.post(
    path="/send_multicast_notification",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def send_many_notification(
    player_id: List[str] = Query(example=["B4uEFjXmoocZqcxiyq2gnQ9X3u72"]),
    title: str = Query(example="Fret not for I am no bug!"),
    message: str = Query(example="I am but a mere 🕷️ from the web portal."),
):
    """
    Send notification to multiple registered players.

    Args:
       player_id: List[str] (Firebase ID)
       title: str
       message: str

    Returns:
        schemas.POSTResponse
    """

    message = await send_multicast_notification(player_id, title, message)
    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": message,
        "user": {},
    }
