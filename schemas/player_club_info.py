from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, PositiveInt, root_validator

import schemas
from CONSTANTS import (
    CANCELLATION_FEE,
    CURRENCY,
    PAYMENT_AND_REFUND_STATUS,
    SPLIT_PAYMENT_FEE,
)
from schemas import BannerImagesUrl


class PlayerClubInfo(schemas.ClubBasic):
    """PlayerClubInfo model to get club info data for players

    - following: Boolean to check if the player is following the club
    - notification: Notification model to get notification data
    - chat_id: Chat id of the club with the player
    """

    id: str = Field(alias="_id")
    email: Optional[EmailStr]  # type: ignore
    timezone: Optional[str]  # type: ignore
    currency: Optional[CURRENCY]  # type: ignore
    sports_available: Optional[schemas.ClubSportsAvailable]  # type: ignore
    number_of_courts: Optional[schemas.ClubCourtsNumber]  # type: ignore
    permissions: Optional[schemas.ClubPermissions] = Field(
        default=schemas.ClubPermissions(
            mobile_booking=False,
            booking=True,
            statistics=True,
            ai_analytics=True,
            my_club=True,
            community=True,
            chat=True,
        )
    )
    following: Optional[bool]
    membership_status: Optional[
        bool
    ] = True  # memebership_status will be deprecated in the future
    discount: Optional[float]
    notification: Optional[schemas.Notification]
    chat_id: Optional[str]
    club_coin: Optional[float] = 0
    next_reward_coin: Optional[float]
    cancellation_fee: Optional[float] = 1
    split_payment_fee: Optional[float] = 1
    multi_membership: Optional[bool] = True
    default_cancellation_time_booking: Optional[int]

    # validator for permissions such that if id is null, permissions is set to None
    @root_validator
    def set_permissions_and_cancellation_fee(cls, values):
        if not values.get("id"):
            values["permissions"] = None

        if values.get("currency"):
            values["cancellation_fee"] = CANCELLATION_FEE.get(
                values.get("currency", "").upper(), 1
            )
            values["split_payment_fee"] = SPLIT_PAYMENT_FEE.get(
                values.get("currency", "").upper(), 1
            )

        return values

    class Config:
        schema_extra = {
            "example": {
                "name": "Club Name",
                "email": "club@email.com",
                "phone_number": "1234567890",
                "photo_url": "https://www.google.com",
                "timezone": "Asia/Dhaka",
                "currency": "USD",
                "address": "Address",
                "postal_code": 12345,
                "city": "City",
                "state": "State",
                "country": "Country",
                "loc": {
                    "type": "Point",
                    "coordinates": [12.3456, 78.9012],
                },
                "about_the_hall": "About the club",
                "organisation_name": "Organisation Name",
                "organisation_no": "Organisation Number",
                "contact": {
                    "telephone": "1234567890",
                    "contact_email": "meeyad@gmail.com",
                    "website": "www.meeyad.com",
                    "facebook": "www.facebook.com/meeyad",
                    "twitter": "www.twitter.com/meeyad",
                },
                "opening_hours": {
                    "sat": {"opening": "08:00", "closing": "23:00"},
                    "sun": {"opening": "08:00", "closing": "23:00"},
                    "mon": {"opening": "08:00", "closing": "23:00"},
                    "tue": {"opening": "08:00", "closing": "23:00"},
                    "wed": {"opening": "08:00", "closing": "23:00"},
                    "thu": {"opening": "08:00", "closing": "23:00"},
                    "fri": {"opening": "08:00", "closing": "23:00"},
                },
                "sports_available": {
                    "padel": True,
                    "tennis": True,
                    "badminton": True,
                    "squash": True,
                    "pickleball": True,
                },
                "number_of_courts": {
                    "indoor_courts": {
                        "status": True,
                        "total": 1,
                    },
                    "outdoor_courts": {
                        "status": True,
                        "total": 1,
                    },
                    "single_courts": {
                        "status": True,
                        "total": 1,
                    },
                    "double_courts": {
                        "status": False,
                        "total": 0,
                    },
                },
                "additional_information": {
                    "free_parking": True,
                    "shop": True,
                    "cafe_restaurant": True,
                    "dressing_room": True,
                    "conference_rooms": True,
                    "handicapped": True,
                    "rental": True,
                    "other": {
                        "other_field_1": True,
                        "other_field_2": False,
                    },
                },
                "permissions": {
                    "booking": False,
                    "statistics": True,
                    "ai_analytics": True,
                    "my_club": True,
                    "community": True,
                    "chat": True,
                },
                "following": True,
                "membership_status": True,
                "discount": 10,
                "club_coin": 100,
                "next_reward_coin": 100,
                "notification": {
                    "status": True,
                    "match_post": True,
                    "tournament_post": True,
                    "training_post": True,
                },
                "chat_id": "39myrc9348mrxt3794",
                "cancellation_fee": 1,
                "split_payment_fee": 0.1,
            }
        }


class PlayerFollowingClub(schemas.ClubSummaryFields):
    following: bool
    club_coin: Optional[int] = 0
    next_reward_coin: Optional[int]
    distance_in_km: Optional[float]
    mongodb_id: Optional[str]
    banner_images_url: Optional[List[Optional[BannerImagesUrl]]]


class PlayerFollowingClubList(BaseModel):
    following_clubs: List[Optional[PlayerFollowingClub]]

    class Config:
        schema_extra = {
            "example": {
                "following_clubs": [
                    {
                        "_id": "club_id",
                        "name": "Club Name",
                        "photo_url": "https://www.google.com",
                        "timezone": "Asia/Dhaka",
                        "currency": "USD",
                        "address": "Address",
                        "postal_code": 12345,
                        "city": "City",
                        "state": "State",
                        "country": "Country",
                        "loc": {
                            "type": "Point",
                            "coordinates": [12.3456, 78.9012],
                        },
                        "opening_hours": {
                            "sat": {"opening": "08:00", "closing": "23:00"},
                            "sun": {"opening": "08:00", "closing": "23:00"},
                            "mon": {"opening": "08:00", "closing": "23:00"},
                            "tue": {"opening": "08:00", "closing": "23:00"},
                            "wed": {"opening": "08:00", "closing": "23:00"},
                            "thu": {"opening": "08:00", "closing": "23:00"},
                            "fri": {"opening": "08:00", "closing": "23:00"},
                        },
                        "permissions": {
                            "booking": True,
                            "statistics": True,
                            "ai_analytics": True,
                            "my_club": True,
                            "community": True,
                            "chat": True,
                        },
                        "following": True,
                        "club_coin": 100,
                        "next_reward_coin": 100,
                        "distance_in_km": 0.5,
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            }
                        ],
                    },
                    {
                        "_id": "club_id",
                        "name": "Club Name",
                        "photo_url": "https://www.google.com",
                        "timezone": "Asia/Dhaka",
                        "currency": "USD",
                        "address": "Address",
                        "postal_code": 12345,
                        "city": "City",
                        "state": "State",
                        "country": "Country",
                        "loc": {
                            "type": "Point",
                            "coordinates": [12.3456, 78.9012],
                        },
                        "opening_hours": {
                            "sat": {"opening": "08:00", "closing": "23:00"},
                            "sun": {"opening": "08:00", "closing": "23:00"},
                            "mon": {"opening": "08:00", "closing": "23:00"},
                            "tue": {"opening": "08:00", "closing": "23:00"},
                            "wed": {"opening": "08:00", "closing": "23:00"},
                            "thu": {"opening": "08:00", "closing": "23:00"},
                            "fri": {"opening": "08:00", "closing": "23:00"},
                        },
                        "permissions": {
                            "booking": True,
                            "statistics": True,
                            "ai_analytics": True,
                            "my_club": True,
                            "community": True,
                            "chat": True,
                        },
                        "following": True,
                        "club_coin": 100,
                        "next_reward_coin": 100,
                        "distance_in_km": 0.5,
                    },
                ]
            }
        }


class UpdatePlayerClubStatus(BaseModel):
    """Update player club status model

    - following: Boolean to check if the player is following the club
    - notification: Notification model to get notification data
    - chat_id: Chat id of the club with the player
    """

    following: Optional[bool]
    notification: Optional[schemas.Notification]
    chat_id: Optional[str]

    class Config:
        schema_extra = {
            "example": {
                "following": True,
                "notification": {
                    "status": True,
                    "match_post": True,
                    "tournament_post": True,
                    "training_post": True,
                },
                "chat_id": "39myrc9348mrxt3794",
            }
        }


class Follower(BaseModel):
    """Get a document from followers collection

    - club_id: Club id
    - player_id: Player id
    - membership_id: Membership id
    - credit: Credit of the player
    - following: Boolean to check if the player is following the club
    - club_coin: Club coin of the player
    - notification: Notification model to get notification data
    - chat_id: Chat id of the club with the player
    """

    club_id: str
    player_id: str
    membership_id: Optional[str] = Field(default=None)
    credit: int = Field(default=0)
    following: bool = Field(default=False)
    club_coin: int = Field(default=0)
    notification: schemas.Notification = Field(default=schemas.Notification())
    chat_id: Optional[str] = Field(default=None)
    payment_status: Optional[PAYMENT_AND_REFUND_STATUS]
    next_payment: Optional[PositiveInt]
    memberships: Optional[List] = []

    class Config:
        """Follower model config"""

        schema_extra = {
            "example": {
                "club_id": "39myrc9348mrxt3794",
                "player_id": "39myrc9348mrxt3794",
            }
        }


class FollowingClubCoinInfo(BaseModel):
    active_reward_system: bool = False
    club_id: str
    club_name: Optional[str] = ""
    address: Optional[str]
    city: Optional[str]
    club_coin: Optional[int] = 0
    next_reward_coin: Optional[int] = 0

    class Config:
        schema_extra = {
            "example": {
                "active_reward_system": False,
                "club_id": "39myrc9348mrxt3794",
                "club_name": "Club Name",
                "address": "Address",
                "city": "City",
                "club_coin": 100,
                "next_reward_coin": 0,
            }
        }
