import time
from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, PositiveInt, root_validator, validator

from CONSTANTS import MEMBERSHIP_TYPES, PAYMENT_AND_REFUND_STATUS, PREFERRED_PLAYTIME
from schemas.generic import ObjectIdStr


class GetMembershipMember(BaseModel):
    """GetMember model to get all members."""

    id: str
    name: str
    photo_url: Optional[str]
    player_id: str
    membership_name: str
    start_date: str
    end_date: Optional[str]

    class Config:
        """GetMember model config."""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "id": "9879869",
                "name": "John Doe",
                "photo_url": "https://example.com/photo.jpg",
                "player_id": "1111111",
                "membership_name": "United Gold",
                "start_date": "1660000000000",
                "end_date": "1660000000000",
            }
        }


class GetMembershipMembers(BaseModel):
    """GetMembershipMembers model to get the members list of a membership"""

    members: List[GetMembershipMember]

    class Config:
        """GetMembershipMembers model config."""

        schema_extra = {
            "example": {
                "members": [
                    {
                        "id": "9879869",
                        "name": "John Doe",
                        "photo_url": "https://example.com/photo.jpg",
                        "player_id": "12345678",
                        "membership_name": "United Gold",
                        "start_date": "1660000000000",
                        "end_date": "1660000000000",
                    },
                    {
                        "id": "9879869",
                        "name": "John Doe",
                        "photo_url": "https://example.com/photo.jpg",
                        "player_id": "12345678",
                        "membership_name": "United Gold",
                        "start_date": "1660000000000",
                        "end_date": "1660000000000",
                    },
                ]
            }
        }


class GetMembershipMemberInfo(BaseModel):
    """GetFollowersAndMembers model to get all followers and members."""

    id: str
    membership_name: str
    name: str
    photo_url: Optional[str]
    email: EmailStr
    phone_number: Optional[str]
    address: Optional[str]


class GetFollowerAndMember(BaseModel):
    """GetFollowerAndMember model to get some info of all followers and members."""

    id: str
    player_id: str
    name: str = ""
    photo_url: Optional[str]
    memberships: Optional[List[Dict]]
    credit: float
    following: bool = False
    followDate: Optional[datetime]
    unfollowDate: Optional[datetime]

    class Config:
        """GetFollowerAndMember model config."""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "id": "9879869",
                "player_id": "9879869",
                "name": "John Doe",
                "photo_url": "https://example.com/photo.jpg",
                "membership_id": "9879869",
                "membership_name": "United Gold",
                "credit": 0,
                "following": True,
            }
        }


class GetFollowersAndMembers(BaseModel):
    """GetFollowersAndMembers model to get a list of all followers and members."""

    followers_and_members: List[GetFollowerAndMember]

    class Config:
        """GetFollowersAndMembers model config."""

        schema_extra = {
            "example": {
                "followers_and_members": [
                    {
                        "id": "9879869",
                        "player_id": "9879869",
                        "name": "John Doe",
                        "photo_url": "https://example.com/photo.jpg",
                        "membership_id": "9879869",
                        "membership_name": "United Gold",
                        "credit": 0,
                        "following": True,
                    },
                    {
                        "id": "9879869",
                        "player_id": "9879869",
                        "name": "John Doe",
                        "photo_url": "https://example.com/photo.jpg",
                        "membership_id": "9879869",
                        "membership_name": "United Gold",
                        "credit": 0,
                        "following": False,
                    },
                ]
            }
        }


class GetFollowerSubscriptionInfo(BaseModel):
    id: Optional[str]
    amount: Optional[int]
    currency: Optional[str]
    planDurationInMonth: Optional[str]
    createdAt: Optional[datetime] = None
    updatedAt: Optional[datetime] = None


class GameInterestLevel(BaseModel):
    name: Optional[str]
    im: Optional[float]
    des: Optional[str]


class GameInterests(BaseModel):
    gameType: Optional[str]
    level: Optional[GameInterestLevel]
    points: Optional[float]


class Membership(BaseModel):
    membership_id: str
    subscription_id: Optional[str] = None
    start_datetime: PositiveInt
    end_datetime: Optional[PositiveInt]

    @root_validator
    def validate_start_end_datetime(cls, values):
        """Validate start and end datetime."""
        if values.get("start_date") and (
            values["start_date"] >= values["end_date"]
            or int(time.time() * 1e3) >= values["end_date"]
        ):
            raise ValueError(
                "Start time or current time cannot be greater than or equal to end time."
            )
        return values


class GetFollowersAndMembersInfo(BaseModel):
    """GetFollowersAndMembers model to get all followers and members."""

    address: Optional[str]
    email: EmailStr
    name: Optional[str]
    phone_number: Optional[str]
    photo_url: Optional[str]
    user_mongo_id: Optional[str]
    preferred_playtime: List[Optional[PREFERRED_PLAYTIME]]
    followDate: Optional[datetime] = None
    subscription_info: Optional[List[GetFollowerSubscriptionInfo]]
    membership_info: Optional[List[Dict]]
    game_interests: List[Optional[GameInterests]]
    memberships: List[Optional[Membership]]

    class Config:
        """GetFollowersAndMembers model config."""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "id": "9879869",
                "address": "123 Street",
                "email": "abdc@email.com",
                "phone_number": "123456789",
                "user_mongo_id": "5f862c739643a216ead12225",
                "preferred_playtime": ["morning", "afternoon"],
                "game_interests": [
                    {
                        "gameType": "padel",
                        "level": {"name": "name1.5", "im": 1.5, "des": "des1.5"},
                        "points": 150,
                    },
                    {
                        "gameType": "tennis",
                        "level": {"name": "name1.5", "im": 1.5, "des": "des1.5"},
                        "points": 150,
                    },
                ],
            }
        }


class CreateMember(BaseModel):
    """CreateMember model to add a player to a membership to create a member."""

    player_id: str
    membership_id: ObjectIdStr
    membership_type: MEMBERSHIP_TYPES
    start_datetime: Optional[int]
    end_datetime: Optional[int]
    credit: Optional[float] = Field(default=0, ge=0)
    note: Optional[str]

    class Config:
        """CreateMember model config."""

        schema_extra = {
            "example": {
                "player_id": "player_id_oaisejfoase_246",
                "membership_id": "123",
                "membership_type": "Private",
                "start_datetime": 12345,
                "end_datetime": 12345,
                "credit": 0,
                "note": "note",
            }
        }


class InsertFollowerAndMember(CreateMember):
    """InsertFollowerAndMember model to insert a follower and member."""

    club_id: str
    following: bool = Field(default=False)
    payment_status: Optional[PAYMENT_AND_REFUND_STATUS]
    next_payment: Optional[PositiveInt]
    start_datetime: Optional[int]
    end_datetime: Optional[int]


class UpdateMember(BaseModel):
    """UpdateMember model to update a member."""

    membership_id: Optional[ObjectIdStr]
    credit: Optional[float] = Field(ge=0)
    payment_status: Optional[PAYMENT_AND_REFUND_STATUS]
    next_payment: Optional[PositiveInt]
    credit_expire_date: Optional[int]
    note: Optional[str]
    start_datetime: Optional[int]
    end_datetime: Optional[int]

    @validator("credit")
    def validate_credits(cls, v):
        """Validate credits"""
        if v:
            return round(v, 2)
        return None

    @root_validator
    def validate_datetime(cls, values):
        """Validate start_datetime and end_datetime"""
        start_datetime = values.get("start_datetime")
        end_datetime = values.get("end_datetime")
        if start_datetime is not None and end_datetime is not None:
            if start_datetime == end_datetime:
                raise ValueError("start_datetime and end_datetime cannot be equal.")
            elif start_datetime > end_datetime:
                raise ValueError("start_datetime must be less than end_datetime.")
        return values

    class Config:
        """UpdateMember model config."""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "membership_id": "123",
                "credit": 1,
                "credit_expire_date": 1708736333000,
                "note": "note",
            }
        }
