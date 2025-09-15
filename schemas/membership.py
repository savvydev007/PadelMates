import time
from typing import Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, PositiveInt, root_validator

import utils
from CONSTANTS import (
    BINDING_PERIOD,
    CLUB_SPORT_TYPES,
    DISCOUNT_ACTIVITY_TYPE,
    MEMBERSHIP_TYPES,
    PERIODS,
    PRIVATE_MEMBERSHIP_TYPES,
)

from .member import Membership


class Validity(BaseModel):
    status: bool
    slot_id: Optional[str]


class Discount(BaseModel):
    booking: Validity
    matches: Validity
    tournaments: Validity
    training: Validity


class AddMembership(BaseModel):
    id: str
    subscription_id: Optional[str] = None
    start_datetime: PositiveInt
    end_datetime: Optional[PositiveInt]


class PrivateMembership(BaseModel):
    sub_type: Optional[PRIVATE_MEMBERSHIP_TYPES] = "BASIC"
    member_list: Optional[List[AddMembership]]
    invite_list: Optional[List[EmailStr]]


class PublicMembership(BaseModel):
    product_id: Optional[str]
    price_id: Optional[str]
    period: Optional[PERIODS]
    binding_period: Optional[BINDING_PERIOD]
    usp_1: Optional[str] = Field(None, max_length=500)
    usp_2: Optional[str] = Field(None, max_length=500)
    usp_3: Optional[str] = Field(None, max_length=500)
    usp_4: Optional[str] = Field(None, max_length=500)
    hidden: Optional[bool] = False


class GetMembership(BaseModel):
    id: Optional[str]
    type: Optional[MEMBERSHIP_TYPES]
    sub_type: Optional[PRIVATE_MEMBERSHIP_TYPES]
    price: Optional[float]
    name: Optional[str]
    total_members: Optional[int]
    discount: Optional[float]
    created_by: Optional[str]
    hidden: Optional[bool] = False
    sports: Optional[List[Dict]] = None

    class Config:
        fields = {"id": {"alias": "_id"}}


class GetMemberships(BaseModel):
    """Get Memberships model to get all memberships."""

    memberships: List[GetMembership]

    class Config:
        """GetMemberships model config."""

        schema_extra = {
            "example": {
                "memberships": [
                    {
                        "_id": "d8f5ta8d7fx6ad9f67sd9",
                        "type": "Public",
                        "name": "United Gold",
                        "discount": 25,
                        "total_members": 10,
                        "created_by": "bV5ta8d7fx6ad9f67sd9",
                    },
                    {
                        "_id": "d8f5ta8d7fx6ad9f67sd9",
                        "type": "Public",
                        "name": "United Gold",
                        "discount": 25,
                        "total_members": 10,
                        "created_by": "bV5ta8d7fx6ad9f67sd9",
                    },
                ],
            },
        }


class MembershipActivity(BaseModel):
    activity_type: str
    discount_percentage: int
    status: bool
    slot_id: Optional[str] = None


class MembershipSport(BaseModel):
    member_future_booking_days: Optional[int]
    sport_type: str
    activities: List[MembershipActivity]


class MembershipBasic(BaseModel):
    type: MEMBERSHIP_TYPES
    name: str = Field(..., min_length=3, max_length=100)
    created_by: Optional[str]
    managed_by: Optional[str]
    start_date: PositiveInt
    end_date: Optional[PositiveInt]
    price: Optional[float] = None
    discount: float = Field(..., le=100)
    discount_validity: Optional[Discount]
    information: str = Field(max_length=1000)
    sports: Optional[List[MembershipSport]]


class CreateMembership(PrivateMembership, PublicMembership, MembershipBasic):
    """CreateMembership model to validate frontend data"""

    @root_validator
    def check_type(cls, values):
        """Check type of membership."""
        try:
            if (
                values.get("type") == "Public"
                and not values.get("price")
                and not values.get("period")
            ):
                raise ValueError("Price and period is required")

            if values.get("type") == "Public" and (
                values.get("member_list") or values.get("invite_list")
            ):
                raise ValueError(
                    "Member list and invite list is not allowed for public"
                )

            if values.get("type") == "Private" and (
                values.get("period")
                or values.get("binding_period")
                or values.get("usp_1")
                or values.get("usp_2")
                or values.get("usp_3")
                or values.get("usp_4")
            ):
                raise ValueError(
                    "Price, period, binding_period and usp is not allowed for private membership"
                )
            """Validate member list start_datetime and end_datetime"""

            if (
                values.get("type") == "Private"
                and values.get("sub_type") != "ONE_TIME_PASS"
                and values.get("price", 0) not in [None, 0]
            ):
                raise ValueError(
                    "Price is only allowed for a 'One-Time Pass' private membership."
                )
            if values.get("type") == "Private":
                if (
                    values.get("start_date")
                    and values.get("end_date")
                    and (
                        values["start_date"] >= values["end_date"]
                        or values["end_date"] <= int(time.time() * 1e3)
                    )
                ):
                    raise ValueError(
                        "Start time or current time cannot be greater than or equal to end time."
                    )
                for member in values["member_list"]:

                    if not member.end_datetime:
                        member.end_datetime = values.get(
                            "end_date"
                        )  # Set to parent end_date if not present

                    if (
                        member.start_datetime == member.end_datetime
                        or member.start_datetime > member.end_datetime
                    ):
                        raise ValueError(
                            "Member start_datetime must be before end_datetime and they must not be equal"
                        )

                    if not member.start_datetime >= values["start_date"]:
                        raise ValueError(
                            "Player membership start_datetime must be equal to or greater than start_date"
                        )
                    elif not member.end_datetime <= values["end_date"]:
                        raise ValueError(
                            "Player membership end_datetime must be less than or equal to end_date"
                        )
            return values

        except Exception as e:
            utils.raise_exception(e=e)

    class Config:
        """CreateMembership model config."""

        schema_extra = {
            "example": {
                "type": "Public",
                "name": "United Gold",
                "managed_by": "6437e4de69fff3f7b2049383",
                "start_date": 1630454400000,
                "end_date": 1630454400000,
                "discount": 25,
                "discount_validity": {
                    "booking": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "matches": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "tournaments": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "training": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                },
                "sports": [
                    {
                        "member_future_booking_days": 28,
                        "sport_type": "PADEL",
                        "activities": [
                            {
                                "activity_type": "BOOKING",
                                "discount_percentage": 100,
                                "status": True,
                                "slot_id": "649b76222716373c8941c324",
                            },
                            {
                                "activity_type": "MATCH",
                                "discount_percentage": 100,
                                "status": False,
                                "slot_id": "649b76222716373c8941c324",
                            },
                            {
                                "activity_type": "TOURNAMENT",
                                "discount_percentage": 100,
                                "status": True,
                            },
                            {
                                "activity_type": "TRAINING",
                                "discount_percentage": 100,
                                "status": True,
                                "slot_id": None,
                            },
                        ],
                    },
                    {
                        "member_future_booking_days": 25,
                        "sport_type": "TENNIS",
                        "activities": [
                            {
                                "activity_type": "BOOKING",
                                "discount_percentage": 100,
                                "status": True,
                                "slot_id": "649b76222716373c8941c324",
                            },
                            {
                                "activity_type": "MATCH",
                                "discount_percentage": 100,
                                "status": False,
                                "slot_id": "649b76222716373c8941c324",
                            },
                            {
                                "activity_type": "TOURNAMENT",
                                "discount_percentage": 100,
                                "status": True,
                            },
                            {
                                "activity_type": "TRAINING",
                                "discount_percentage": 100,
                                "status": True,
                                "slot_id": None,
                            },
                        ],
                    },
                ],
                "information": "This is a public membership",
                "price": 100,
                "period": "Monthly",
                "binding_period": "1",
                "usp_1": "20% on matches and trainings",
                "usp_2": "Free tshirt and water bottle",
                "usp_3": "20% on matches and trainings",
                "usp_4": "Free tshirt and water bottle",
                "member_list": [
                    {
                        "membership_id": "LNNK04X34naCozya5h07DUri98D2",
                        "start_datetime": 1630454400000,
                        "end_datetime": 1830454400000,
                        "subscription_id": "null",
                    },
                ],
                "invite_list": ["player@email.com"],
            }
        }


class InsertMembership(MembershipBasic, PublicMembership):
    club_id: str
    created_by: Optional[str]


class InsertPublicMembership(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    type: MEMBERSHIP_TYPES
    club_id: str
    created_by: Optional[str]
    managed_by: Optional[str]
    product_id: Optional[str]
    price_id: Optional[str]
    start_date: PositiveInt
    end_date: Optional[PositiveInt] = None
    price: Optional[float]
    period: Optional[PERIODS]
    binding_period: Optional[BINDING_PERIOD]
    usp_1: Optional[str] = Field(None, max_length=500)
    usp_2: Optional[str] = Field(None, max_length=500)
    usp_3: Optional[str] = Field(None, max_length=500)
    usp_4: Optional[str] = Field(None, max_length=500)
    information: str = Field(max_length=1000)
    discount: float = Field(..., le=100)
    discount_validity: Optional[Discount]
    sports: Optional[List[MembershipSport]]
    hidden: Optional[bool] = False


class InsertPrivateMembership(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    type: MEMBERSHIP_TYPES
    sub_type: Optional[PRIVATE_MEMBERSHIP_TYPES] = "BASIC"
    price: Optional[float] = None
    club_id: str
    created_by: Optional[str]
    managed_by: Optional[str]
    start_date: PositiveInt
    end_date: PositiveInt
    information: str = Field(max_length=1000)
    discount: float = Field(..., le=100)
    discount_validity: Optional[Discount]
    sports: Optional[List[MembershipSport]]


class GetMembershipInfo(BaseModel):
    id: Optional[str]
    name: Optional[str]
    type: Optional[MEMBERSHIP_TYPES]
    sub_type: Optional[PRIVATE_MEMBERSHIP_TYPES]
    club_id: Optional[str]
    created_by: Optional[str]
    managed_by: Optional[str]
    product_id: Optional[str]
    price_id: Optional[str]
    start_date: Optional[int]
    end_date: Optional[int]
    player_start_datetime: Optional[int]
    player_end_datetime: Optional[int]
    price: Optional[float]
    period: Optional[PERIODS]
    binding_period: Optional[BINDING_PERIOD]
    duration: Optional[int]
    usp_1: Optional[str]
    usp_2: Optional[str]
    usp_3: Optional[str]
    usp_4: Optional[str]
    information: Optional[str]
    discount: Optional[float]
    discount_validity: Optional[Discount]
    sports: Optional[List[MembershipSport]]
    hidden: Optional[bool] = False
    removed: Optional[bool] = False

    @root_validator
    def add_duration(cls, values):
        try:
            if values.get("period"):
                values["duration"] = 1 if values["period"] == "Monthly" else 12
            return values

        except Exception as e:
            utils.raise_exception(e=e)

    class Config:
        """GetMembershipInfo model config."""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "d8f5ta8d7fx6ad9f67sd9",
                "type": "Public",
                "name": "United Gold",
                "managed_by": "6437e4de69fff3f7b2049383",
                "start_date": 1630454400000,
                "end_date": 1630454400000,
                "discount": 25,
                "discount_validity": {
                    "booking": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "matches": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "tournaments": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "training": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                },
                "information": "This is a public membership",
                "price": 100,
                "period": "Monthly",
                "binding_period": "1",
                "usp_1": "20% on matches and trainings",
                "usp_2": "Free tshirt and water bottle",
                "usp_3": "20% on matches and trainings",
                "usp_4": "Free tshirt and water bottle",
            },
        }


class UpdateMembership(BaseModel):
    name: Optional[str] = Field(min_length=3, max_length=100)
    type: Optional[MEMBERSHIP_TYPES]
    sub_type: Optional[PRIVATE_MEMBERSHIP_TYPES]
    price: Optional[float]
    managed_by: Optional[str]
    discount: Optional[float] = Field(le=100)
    start_date: Optional[PositiveInt]
    end_date: Optional[PositiveInt]
    discount_validity: Optional[Discount]
    sports: Optional[List[MembershipSport]]
    information: Optional[str] = Field(None, max_length=1000)
    usp_1: Optional[str] = Field(None, max_length=500)
    usp_2: Optional[str] = Field(None, max_length=500)
    usp_3: Optional[str] = Field(None, max_length=500)
    usp_4: Optional[str] = Field(None, max_length=500)
    hidden: Optional[bool] = False
    member_list: Optional[List[AddMembership]]

    @root_validator
    def validate_start_end_date(cls, values):
        """Validate start and end datetime."""
        try:

            if values.get("type") == "Private":
                if (
                    values.get("start_date") is not None
                    and values.get("end_date") is None
                ) or (
                    values.get("start_date") is None
                    and values.get("end_date") is not None
                ):
                    raise ValueError("Provide both start and end time or None.")

                if values.get("start_date") and (
                    values["start_date"] >= values["end_date"]
                    or int(time.time() * 1e3) >= values["end_date"]
                ):
                    raise ValueError(
                        "Start time or current time cannot be greater than or equal to end time."
                    )
                for member in values["member_list"]:
                    if member.end_datetime is None:
                        member_end_datetime = values.get("end_date")
                    else:
                        member_end_datetime = member.end_datetime
                    if not member.start_datetime < member_end_datetime:
                        raise ValueError(
                            "Member start_datetime must be before end_datetime and they must not be equal"
                        )
                    if not member.start_datetime >= values["start_date"]:
                        raise ValueError(
                            "Player membership start_datetime must be equal to or greater than start_date"
                        )
                    if member.end_datetime is not None:
                        if not member.end_datetime <= values["end_date"]:
                            raise ValueError(
                                "Player membership end_datetime must be less than or equal to end_date"
                            )
            if "price" in values and values["price"] is None:
                del values["price"]
            if "sub_type" in values:
                del values["sub_type"]
        except Exception as e:
            utils.raise_exception(e=e)
        return values

    class Config:
        """UpdateMembership model config."""

        schema_extra = {
            "example": {
                "name": "United Gold",
                "managed_by": "6437e4de69fff3f7b2049383",
                "discount": 25,
                "start_date": 1630454400000,
                "end_date": 1630454400000,
                "discount_validity": {
                    "booking": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "matches": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "tournaments": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                    "training": {
                        "status": True,
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                    },
                },
                "sports": [
                    {
                        "member_future_booking_days": 28,
                        "sport_type": "PADEL",
                        "activities": [
                            {
                                "activity_type": "BOOKING",
                                "discount_percentage": 100,
                                "status": True,
                                "slot_id": "649b76222716373c8941c324",
                            },
                            {
                                "activity_type": "MATCH",
                                "discount_percentage": 100,
                                "status": False,
                                "slot_id": "649b76222716373c8941c324",
                            },
                            {
                                "activity_type": "TOURNAMENT",
                                "discount_percentage": 100,
                                "status": True,
                            },
                            {
                                "activity_type": "TRAINING",
                                "discount_percentage": 100,
                                "status": True,
                                "slot_id": None,
                            },
                        ],
                    },
                    {
                        "member_future_booking_days": 25,
                        "sport_type": "TENNIS",
                        "activities": [
                            {
                                "activity_type": "BOOKING",
                                "discount_percentage": 100,
                                "status": True,
                                "slot_id": "649b76222716373c8941c324",
                            },
                            {
                                "activity_type": "MATCH",
                                "discount_percentage": 100,
                                "status": False,
                                "slot_id": "649b76222716373c8941c324",
                            },
                            {
                                "activity_type": "TOURNAMENT",
                                "discount_percentage": 100,
                                "status": True,
                            },
                            {
                                "activity_type": "TRAINING",
                                "discount_percentage": 100,
                                "status": True,
                                "slot_id": None,
                            },
                        ],
                    },
                ],
                "information": "This is a public membership",
                "price": 100,
                "period": "Monthly",
                "binding_period": "1",
                "usp_1": "20% on matches and trainings",
                "usp_2": "Free tshirt and water bottle",
                "usp_3": "20% on matches and trainings",
                "usp_4": "Free tshirt and water bottle",
            },
        }


class GetPlayerMembership(GetMembershipInfo):
    is_member: Optional[bool] = False


class GetPlayerMemberships(BaseModel):
    memberships: List[GetPlayerMembership]

    class Config:
        schema_extra = {
            "example": {
                "memberships": [
                    {
                        "_id": "d8f5ta8d7fx6ad9f67sd9",
                        "type": "Public",
                        "name": "United Gold",
                        "managed_by": "6437e4de69fff3f7b2049383",
                        "start_date": 1630454400000,
                        "end_date": 1630454400000,
                        "discount": 25,
                        "discount_validity": {
                            "booking": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "matches": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "tournaments": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "training": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                        },
                        "information": "This is a public membership",
                        "price": 100,
                        "period": "Monthly",
                        "binding_period": "1",
                        "usp_1": "20% on matches and trainings",
                        "usp_2": "Free tshirt and water bottle",
                        "usp_3": "20% on matches and trainings",
                        "usp_4": "Free tshirt and water bottle",
                        "is_member": True,
                    },
                    {
                        "_id": "d8f5ta8d7fx6ad9f67sd9",
                        "type": "Public",
                        "name": "United Gold",
                        "managed_by": "6437e4de69fff3f7b2049383",
                        "start_date": 1630454400000,
                        "end_date": 1630454400000,
                        "discount": 25,
                        "discount_validity": {
                            "booking": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "matches": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "tournaments": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "training": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                        },
                        "information": "This is a public membership",
                        "price": 100,
                        "period": "Monthly",
                        "binding_period": "1",
                        "usp_1": "20% on matches and trainings",
                        "usp_2": "Free tshirt and water bottle",
                        "usp_3": "20% on matches and trainings",
                        "usp_4": "Free tshirt and water bottle",
                        "is_member": False,
                    },
                ]
            }
        }


class DiscountValidity(BaseModel):
    status: bool
    slot_id: str


class GetAllPlayerMembership(GetMembershipInfo):
    club_name: Optional[str]
    timezone: Optional[str]
    currency: Optional[str]

    club_address: Optional[str]
    club_postal_code: Optional[str]
    club_city: Optional[str]
    club_state: Optional[str]
    club_country: Optional[str]


class GetAllPlayerMemberships(BaseModel):
    memberships: List[GetAllPlayerMembership]

    class Config:
        schema_extra = {
            "example": {
                "memberships": [
                    {
                        "club_name": "United Club",
                        "timezone": "Asia/Kolkata",
                        "currency": "INR",
                        "club_address": "United Club, 123, United Street",
                        "club_postal_code": "123456",
                        "club_city": "United City",
                        "club_state": "United State",
                        "club_country": "United Country",
                        "_id": "d8f5ta8d7fx6ad9f67sd9",
                        "type": "Public",
                        "name": "United Gold",
                        "managed_by": "6437e4de69fff3f7b2049383",
                        "start_date": 1630454400000,
                        "end_date": 1630454400000,
                        "discount": 25,
                        "discount_validity": {
                            "booking": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "matches": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "tournaments": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "training": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                        },
                        "information": "This is a public membership",
                        "price": 100,
                        "period": "Monthly",
                        "binding_period": "1",
                        "usp_1": "20% on matches and trainings",
                        "usp_2": "Free tshirt and water bottle",
                        "usp_3": "20% on matches and trainings",
                        "usp_4": "Free tshirt and water bottle",
                    },
                    {
                        "club_name": "United Club",
                        "timezone": "Asia/Kolkata",
                        "currency": "INR",
                        "club_address": "United Club, 123, United Street",
                        "club_postal_code": "123456",
                        "club_city": "United City",
                        "club_state": "United State",
                        "club_country": "United Country",
                        "_id": "d8f5ta8d7fx6ad9f67sd9",
                        "type": "Public",
                        "name": "United Gold",
                        "managed_by": "6437e4de69fff3f7b2049383",
                        "start_date": 1630454400000,
                        "end_date": 1630454400000,
                        "discount": 25,
                        "discount_validity": {
                            "booking": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "matches": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "tournaments": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                            "training": {
                                "status": True,
                                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                            },
                        },
                        "information": "This is a public membership",
                        "price": 100,
                        "period": "Monthly",
                        "binding_period": "1",
                        "usp_1": "20% on matches and trainings",
                        "usp_2": "Free tshirt and water bottle",
                        "usp_3": "20% on matches and trainings",
                        "usp_4": "Free tshirt and water bottle",
                    },
                ]
            }
        }


class PlayerMembershipDiscount(BaseModel):
    """PlayerMembershipDiscount model to get the discount of a player membership."""

    player_ids: List[str]
    club_id: str
    activity_type: DISCOUNT_ACTIVITY_TYPE
    sport_type: Optional[CLUB_SPORT_TYPES] = "PADEL"
    start_datetime: int
    end_datetime: int

    @root_validator
    def validate_start_end_datetime(cls, values):
        """Validate start and end datetime."""
        try:
            if values.get("start_datetime") >= values["end_datetime"]:
                raise ValueError("Start datetime cannot be greater than end datetime")
        except Exception as e:
            utils.raise_exception(e=e)
        return values

    class Config:
        """PlayerMembershipDiscount model config."""

        schema_extra = {
            "example": {
                "player_ids": [
                    "eIgWfTPQ5TdkysPrrwutYfzz6Vf2",
                    "V3W9gYJdRSUlSUN7FwPScFF0VYo2",
                    "wx1tiYMcLvXBnVCWq89rXyGvYK43",
                    "vK99l14t2Ih3ywoBMlJBj2Fdluk2",
                    "mXkGo1RMWAXSVKr34bFXy5yonj62",
                    "rjvGnaARI5hHbU356hSKouNTbFp1",
                    "qKUowA6AqmcJy2RUNX1vx2DMOXz1",
                    "jA8eoKKgGXVxg1ouIg4k0dIK0dI3",
                    "YoiIOhZNIwb8WvgVKmswC0jiF3q2",
                    "0H8qlxsJdOZ8VN7jvGdJer87jTB3",
                    "TRz181Fj8Vd2LtDbAoyEyQbMBJD2",
                    "eIgWfTPQ5TdkysPrrwutYfzz6Vf3",
                    "bZ76q1IkhfZIZEKktugbj7lPvqs2",
                    "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                    "xFagDb3hhiQxCi8ugpy90RR7cCi1",
                    "cjaEGg8VGrPqnaS6DVEruT6bYAm2",
                    "3LXlIXIxkLg593J4TNh8iLeskS22",
                    "WWWBeyzv1FZWnl18NAlCGFafi7j2",
                    "5d3OXjtT3sgN8p14P7EgO5jg2ff1",
                    "cQPsyxcDaXRrFYN4M56C2jnHhv92",
                ],
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "activity_type": "booking",
                "sport_type": "PADEL",
                "start_datetime": 1685491200000,
                "end_datetime": 1685498400000,
            }
        }
