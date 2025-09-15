from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, PositiveInt

from CONSTANTS import PAYMENT_AND_REFUND_STATUS
from schemas.generic import ObjectIdStr
from utils import get_current_datetime_in_utc


class GetFollower(BaseModel):
    id: Optional[str]
    player_id: Optional[str]
    mongo_id: Optional[str]
    email: Optional[str]
    name: Optional[str]
    photo_url: Optional[str]
    followDate: Optional[datetime]
    unfollowDate: Optional[datetime]
    memberships: Optional[List]
    phone: Optional[str]

    # @root_validator
    # def validate_unfollow(cls, values):
    #     """Validate unfllowDate"""
    #     if "unfollowDate" in values and values.get("unfollowDate", None) is None:
    #         del values["unfollowDate"]
    #     return values

    class Config:
        """Follower model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "39myrc9348mrxt3794",
                "player_id": "39myrc9348mrxt3794",
                "mongo_id": "39myrc9348mrxt3794",
                "name": "John Doe",
                "photo_url": "https://example.com/photo.jpg",
                "phone": "124324",
            }
        }


class GetFollowers(BaseModel):
    """List followers"""

    followers: List[GetFollower]
    total_followers: int

    class Config:
        """Follower model config"""

        schema_extra = {
            "example": {
                "followers": [
                    {
                        "_id": "39myrc9348mrxt3794",
                        "player_id": "39myrc9348mrxt3794",
                        "name": "John Doe",
                        "photo_url": "https://example.com/photo.jpg",
                    },
                    {
                        "_id": "39myrc9348mrxt3794",
                        "player_id": "39myrc9348mrxt3794",
                        "name": "John Doe",
                        "photo_url": "https://example.com/photo.jpg",
                    },
                ],
                "total_followers": 10,
            }
        }


class Notification(BaseModel):
    """Notification model"""

    status: bool = Field(default=True)
    match_post: bool = Field(default=True)
    tournament_post: bool = Field(default=True)
    training_post: bool = Field(default=True)


class FollowerMemberships(BaseModel):
    membership_id: ObjectIdStr
    subcription_id: Optional[ObjectIdStr] = None
    start_datetime: int
    end_datetime: int


class CreateFollower(BaseModel):
    """Create follower"""

    club_id: str
    player_id: str
    membership_id: Optional[str]
    memberships: Optional[List[FollowerMemberships]] = []
    following: Optional[bool] = False
    club_coin: Optional[int] = Field(default=0, ge=0)
    notification: Notification = Field(default=Notification())
    chat_id: Optional[str] = Field(default=None)
    payment_status: Optional[PAYMENT_AND_REFUND_STATUS] = Field(default=None)
    next_payment: Optional[PositiveInt] = Field(default=None)
    subscribe: Optional[bool] = Field(default=True)
    followDate: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)

    class Config:
        """Follower model config"""

        schema_extra = {
            "example": {
                "club_id": "39myrc9348mrxt3794",
                "player_id": "39myrc9348mrxt3794",
            }
        }


class MembershipInfo(BaseModel):
    membership_id: str
    subscription_id: Optional[str] = None
    start_datetime: int
    end_datetime: Optional[int] = None


class InsertFollowerDoc(BaseModel):
    club_id: str
    player_id: str
    membership_id: Optional[str]
    subscription_id: Optional[str]
    chat_id: Optional[str]
    following: Optional[bool] = True
    club_coin: Optional[int] = 0
    notification: Notification = Field(default=Notification())
    payment_status: Optional[PAYMENT_AND_REFUND_STATUS]
    next_payment: Optional[PositiveInt]
    memberships: List[MembershipInfo] = []


class EmailClubFollowers(BaseModel):
    """Send email to the club followers"""

    follower_ids: List[str]
    email_all_followers: Optional[bool] = None
    subject: str
    body: str

    class Config:
        """EmailClubFollowers model config."""

        schema_extra = {
            "example": {
                "follower_ids": [
                    "eIgWfTPQ5TdkysPrrwutYfzz6Vf2",
                    "V3W9gYJdRSUlSUN7FwPScFF0VYo2",
                    "wx1tiYMcLvXBnVCWq89rXyGvYK43",
                    "vK99l14t2Ih3ywoBMlJBj2Fdluk2",
                    "mXkGo1RMWAXSVKr34bFXy5yonj62",
                ],
                "subject": "Subject of email",
                "body": "Body of the email",
                "email_all_followers": False,
            }
        }


class UnsubscribeRequestBody(BaseModel):
    """Send email to the club followers"""

    player_id: str
    club_id: str
    token: str

    class Config:
        """EmailClubFollowers model config."""

        schema_extra = {
            "example": {
                "player_id": "eIgWfTPQ5TdkysPrrwutYfzz6Vf2",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "token": "bccdd39d72dc16048069b8ae4e6af5d4",
            }
        }
