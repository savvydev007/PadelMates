from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from phonenumbers import is_valid_number, parse
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    PositiveFloat,
    PositiveInt,
    SecretStr,
    root_validator,
)

import utils
from CONSTANTS import ACTIVITY_TYPE, PREFERRED_PLAYTIME, SPORTS_AVAILABLE


class PlayerUserSignup(BaseModel):
    """Player Authentication model to validate the Player data at registration."""

    firebaseUID: Optional[str]

    email: EmailStr
    phone: Optional[str]
    password: SecretStr

    name: str = Field(..., min_length=3, max_length=100)
    profilePic: Optional[str]

    rating: Optional[PositiveFloat] = Field(default=0.0, const=True)
    noOfGames: Optional[PositiveInt] = Field(default=0, const=True)
    noOfTrainings: Optional[PositiveInt] = Field(default=0, const=True)
    noOfTournaments: Optional[PositiveInt] = Field(default=0, const=True)

    isExistingUser: Optional[bool] = Field(default=False, const=True)
    onboarding: Optional[bool] = Field(default=False, const=True)
    createdAt: Optional[datetime] = Field(
        default_factory=utils.get_current_datetime_in_utc,
        const=True,
    )
    updatedAt: Optional[datetime] = Field(
        default_factory=utils.get_current_datetime_in_utc,
        const=True,
    )

    @root_validator
    def validate_phone(cls, values):
        try:
            if values["phone"]:
                assert is_valid_number(
                    parse(values["phone"], None)
                ), "Invalid phone number"
            return values

        except Exception as e:
            utils.raise_exception(e=e)

    class Config:
        """PlayerSignup model config."""

        schema_extra = {
            "example": {
                "name": "Player Name",
                "profilePic": "https://example.com/photo.png",
                "email": "abc@email.com",
                "phone": "+1234567890",
                "password": "password",
            }
        }


class PlayerLevel(BaseModel):
    mame: Optional[str]
    im: Optional[int]
    des: Optional[str]

    @root_validator
    def append_level_to_name_and_des(cls, values):
        try:
            if not values["name"] or not values["des"]:
                values["name"] = f"name{values['im']}"
                values["des"] = f"des{values['im']}"

            return values

        except Exception as e:
            utils.raise_exception(e=e)


class PlayerUserGameInterest(BaseModel):
    userId: str
    gameType: SPORTS_AVAILABLE
    level: PlayerLevel
    preferredTime: List[Optional[PREFERRED_PLAYTIME]] = []

    createdAt: Optional[datetime] = Field(
        default_factory=utils.get_current_datetime_in_utc,
        const=True,
    )
    updatedAt: Optional[datetime] = Field(
        default_factory=utils.get_current_datetime_in_utc,
        const=True,
    )

    class Config:
        """PlayerGameInterest model config."""

        schema_extra = {
            "example": {
                "userId": "1234567890",
                "gameType": "badminton",
                "level": {"name": "name1", "im": 1, "des": "des1"},
                "preferredTime": ["morning", "afternoon"],
            }
        }


class GetUserActivityHistory(BaseModel):
    activity_record_id: Optional[str]
    activity_id: Optional[str]
    activity_type: Optional[ACTIVITY_TYPE]
    start_datetime: int
    stop_datetime: int
    title: str
    min_level: Optional[float]
    max_level: Optional[float]
    paid_amount: Optional[float]

    class Config:
        schema_extra = {
            "example": {
                "activity_record_id": "65a90ebdb36a75bd6f5b99a5",
                "activity_id": "65a90ebdb36a75bd6f5b99a5",
                "start_datetime": 1705734000000,
                "stop_datetime": 1705735800000,
                "title": "testing activity",
                "min_level": 1,
                "max_level": 1,
                "paid_amount": 100,
            }
        }
