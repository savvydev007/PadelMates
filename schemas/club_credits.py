from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, root_validator, validator

from CONSTANTS import CLUB_CREDITS_TYPE
from utils import get_current_datetime_in_utc


class GetClubCredits(BaseModel):
    """GetClubCredits schema for retrieving club credits information."""

    credits_id: Optional[str]
    club_id: Optional[str]
    club_name: Optional[str]
    parent_club_id: Optional[str]
    player_id: Optional[str]
    player_name: Optional[str]
    player_email: Optional[str]
    credit_package_id: Optional[str]
    credit_package_title: Optional[str]
    type: Optional[CLUB_CREDITS_TYPE]
    purchased_price: Optional[float]
    purchased_credits: Optional[float]
    remaining_credits: Optional[float]
    note: Optional[str]
    expire_at: Optional[datetime]
    expired: Optional[bool] = False
    removed: Optional[bool] = False
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]
    allow_usage_in_child_clubs: Optional[bool] = True

    class Config:
        """GetClubCredits model config"""

        schema_extra = {
            "example": {
                "credits_id": "65be70872ba8bb0d55dcc144",
                "club_id": "39myrc9348mrxt3794",
                "club_name": "Hamza club",
                "player_id": "65be7087bb0d55d2ba8cc144",
                "credit_package_id": "65b0d55be70bd2bcc18744a8",
                "credit_package_title": "CREDIT I",
                "type": "PURCHASED",
                "purchased_price": 20.00,
                "purchased_credits": 50.00,
                "remaining_credits": 50.00,
                "expire_at": "2024-02-28T00:00:00",
                "expired": False,
                "removed": False,
                "createdAt": "2024-02-02T06:13:47.132000",
                "updatedAt": "2024-02-02T06:13:47.132000",
            }
        }


class ClubCredits(BaseModel):
    """ClubCredits schema for club credits information."""

    club_id: str
    player_id: str
    player_name: Optional[str]
    player_email: Optional[str]
    credit_package_id: Optional[str]
    credit_package_title: Optional[str]
    type: CLUB_CREDITS_TYPE
    purchased_price: Optional[float]
    purchased_credits: Optional[float]
    remaining_credits: Optional[float]
    note: Optional[str]
    expire_at: Optional[datetime]
    createdAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    updatedAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    allow_usage_in_child_clubs: Optional[bool] = Field(default=True)

    class Config:
        """ClubCredits model config"""

        schema_extra = {
            "example": {
                "credits_id": "65be70872ba8bb0d55dcc144",
                "club_id": "39myrc9348mrxt3794",
                "player_id": "65be7087bb0d55d2ba8cc144",
                "credit_package_id": "65b0d55be70bd2bcc18744a8",
                "credit_package_title": "CREDIT I",
                "type": "PURCHASED",
                "purchased_price": 20.00,
                "purchased_credits": 50.00,
                "remaining_credits": 50.00,
                "expire_at": "2024-02-28T00:00:00",
                "createdAt": "2024-02-02T06:13:47.132000",
                "updatedAt": "2024-02-02T06:13:47.132000",
                "note": "note",
                "allow_usage_in_child_clubs": True,
            }
        }


class CreateClubCredits(BaseModel):
    """CreateClubCredits schema for creating club credits."""

    player_id: str
    expire_at: int
    credits: float = Field(..., gt=0)
    note: Optional[str]
    allow_usage_in_child_clubs: Optional[bool] = Field(default=True)

    @validator("credits")
    def validate_credits(cls, v):
        """Validate credits"""
        if v:
            return round(v, 2)
        return None

    class Config:
        """CreateClubCredits model config"""

        schema_extra = {
            "example": {
                "player_id": "05PwM6GG18TNqfnHZaGNzrwjplk2",
                "expire_at": 1711756800000,
                "credits": 50.10,
                "note": "this is a note",
                "allow_usage_in_child_clubs": True,
            }
        }


class UpdateClubCredits(BaseModel):
    """UpdateClubCredits schema for updating club credits."""

    expire_at: Optional[int]
    increment_credits: Optional[float]
    updatedAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    set_credits: Optional[float] = Field(..., ge=0)
    note: Optional[str]
    allow_usage_in_child_clubs: Optional[bool]

    @root_validator
    def validate_update(cls, values):
        """Validate update"""
        if (
            not values.get("expire_at")
            and not values.get("increment_credits")
            and not values.get("set_credits")
        ):
            raise ValueError(
                "expire_at or increment_credits  or set_credits must be provided"
            )
        if values.get("increment_credits") and values.get("set_credits"):
            raise ValueError("Either increment_credit or set_credits need to provided")
        return values

    @validator("increment_credits")
    def validate_credits(cls, v):
        """Validate credits"""
        if v:
            return round(v, 2)
        return None

    @validator("set_credits")
    def validate_set_credits(cls, v):
        """Validate credits"""
        if v:
            return round(v, 2)
        return None

    class Config:
        """UpdateClubCredits model config"""

        # extra = "forbid"
        schema_extra = {
            "example": {
                "expire_at": 1714435200000,
                "increment_credits": -50.00,
                "set_credits": 100.00,
                "note": "This is another note",
            }
        }
