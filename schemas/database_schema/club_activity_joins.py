from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, validator
from typing_extensions import Literal

from CONSTANTS import (
    JOIN_REQUEST_STATUS,
    PAYMENT_AND_REFUND_STATUS,
    PAYMENT_METHOD,
    PAYMENT_SERVICE,
)
from utils import raise_exception


class InsertActivityJoins(BaseModel):
    club_id: str
    activity_record_id: str
    activity_id: str
    activity: str
    player_ids: List[str]
    team: bool = False
    game_lead: Optional[str]
    position: Optional[int]
    payment_method: Optional[PAYMENT_METHOD]
    payment_status: Optional[PAYMENT_AND_REFUND_STATUS]
    amount: Optional[Decimal]
    join_request: Optional[JOIN_REQUEST_STATUS]
    waiting: Optional[bool]
    invited: Optional[bool]
    removed: Optional[bool] = False
    payment_service: Optional[List[PAYMENT_SERVICE]]
    description: Optional[str]

    class Config:
        schema_extra = {
            "example": {
                "club_id": "club_id",
                "activity_record_id": "activity_records_id",
                "activity_id": "activity_id",
                "activity": "activity_type",
                "player_ids": "[player_id]",
                "team": False,
                "game_lead": None,
                "position": None,
                "payment_method": "PAY_DIRECT",
                "payment_status": "PENDING",
                "amount": 11,
                "join_request": "PENDING",
                "waiting": False,
                "invited": False,
                "removed": False,
                "payment_service": ["CREDIT"],
                "description": "This is a demo description.",
            }
        }


class UpdateActivityJoinsPaymentInfo(BaseModel):
    payment_service: Literal[PAYMENT_SERVICE]
    amount: float
    description: Optional[str] = ""

    @validator("amount")
    def round_amount(cls, v):
        """Round amount to 2 decimal places"""
        try:
            assert v >= 0, "Amount cannot be negative."
        except Exception as e:
            raise_exception(e=e)
        return round(v, 2)


class UpdateActivityJoins(BaseModel):
    arrived: Optional[bool]
    description: Optional[str]
    fully_paid: Optional[bool]
    payment_info: Optional[List[UpdateActivityJoinsPaymentInfo]]

    class Config:
        schema_extra = {
            "example": {
                "arrived": True,
                "description": "This is a demo description.",
                "fully_paid": False,
                "payment_info": [
                    {
                        "payment_service": "CREDIT",
                        "amount": 10,
                        "description": "Credit payment.",
                    },
                    {
                        "payment_service": "CASH",
                        "amount": 20,
                        "description": "Cash payment.",
                    },
                ],
            }
        }
