from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field

from CONSTANTS import (
    JOIN_REQUEST_STATUS,
    PAYMENT_AND_REFUND_STATUS,
    PAYMENT_METHOD,
    PAYMENT_SERVICE,
)
from utils import get_current_datetime_in_utc


class CreditInfo(BaseModel):
    player_id: Optional[str]
    club_id: Optional[str]
    club_name: Optional[str]
    credits: Optional[float] = 0

    class Config:
        schema_extra = {
            "example": {
                "player_id": "643cbcc073db45dd9f0408d7",
                "club_name": "Rexie",
                "credits": 9.0,
                "club_id": "643cbcc073db45dd9f0408d7",
            }
        }


class PlayerInfo(BaseModel):
    team_id: Optional[str]
    team_name: Optional[str]
    player_id: Optional[str]
    name: Optional[str] = "USER_DOES_NOT_EXIST"
    photo_url: Optional[str]

    level: Optional[float]
    level_assessment: Optional[float]
    credit: Optional[float]
    credit_info: List[CreditInfo]

    class Config:
        schema_extra = {
            "example": {
                "player_id": "643cbcc073db45dd9f0408d7",
                "name": "Rexie",
                "photo_url": "https://wakyma.com/blog/wp-content/uploads/2018/06/rexiecat.jpg",
                "level": 9.0,
                "level_assessment": 9.0,
            }
        }


class ActivityParticipants(BaseModel):
    activity_join_id: Optional[str]
    player_info: List[PlayerInfo]
    type: Optional[str] = Field(default="ACTIVITY_JOINS")
    amount: Optional[float]
    fully_paid: Optional[bool]
    arrived: Optional[bool]
    invited: Optional[bool]
    join_request: Optional[JOIN_REQUEST_STATUS]
    payment_status: Optional[PAYMENT_AND_REFUND_STATUS]
    waiting: Optional[bool]
    payment_service: Optional[List[PAYMENT_SERVICE]]
    description: Optional[str]
    payment_info: Optional[List]
    offline_receipt_url: Optional[str]
    combined_receipt_url: Optional[str]
    position: Optional[int]
    online_receipt_url: Optional[str]
    # Deprecated
    # player_id: Optional[str]
    # name: Optional[str] = "USER_DOES_NOT_EXIST"
    # photo_url: Optional[str]
    # paid: Optional[bool] = False

    class Config:
        schema_extra = {
            "example": {
                "activity_join_id": "645e63e2eeef4d3faa24bdf8",
                "player_info": [
                    {
                        "player_id": "643cbcc073db45dd9f0408d7",
                        "name": "Rexie",
                        "photo_url": "https://wakyma.com/blog/wp-content/uploads/2018/06/rexiecat.jpg",
                        "level": 9.0,
                        "level_assessment": 9.0,
                    },
                    {
                        "player_id": "643cbcc073db45dd9f0408d7",
                        "name": "Rexie",
                        "photo_url": "https://wakyma.com/blog/wp-content/uploads/2018/06/rexiecat.jpg",
                        "level": 9.0,
                        "level_assessment": 9.0,
                    },
                ],
                "arrived": False,
                "invited": False,
                "join_request": "PENDING" or "ACCEPTED" or "REJECTED",
                "payment_status": "PENDING"
                or "PAYMENT_PROCESSING"
                or "PAYMENT_SUCCESS"
                or "PAYMENT_FAILED"
                or "REFUND_REQUESTED"
                or "REFUND_PROCESSING"
                or "REFUND_SUCCESS"
                or "REFUND_FAILED",
                "waiting": False,
                "amount": 100.0,
                "payment_service": ["CREDIT"],
                "description": "Demo Description.",
                "offline_receipt_url": "url",
                "online_receipt_url": "url"
                # # Deprecated
                # "player_id": "643cbcc073db45dd9f0408d7",
                # "name": "Rexie",
                # "photo_url": "https://wakyma.com/blog/wp-content/uploads/2018/06/rexiecat.jpg",
                # "paid": False,
            }
        }


class CreditRefundAmount(BaseModel):
    player_id: str
    amount: float = 0.0

    class Config:
        schema_extra = {
            "example": {
                "player_id": "B4uEFjXmoocZqcxiyq2gnQ9X3u72",
                "amount": 45.5,
            }
        }


class ClubCancellationPolicyJobs(BaseModel):
    booking_id: str
    club_id: str
    player_id: str
    credits_to_refund: float
    processed: bool
    createdAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    updatedAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
