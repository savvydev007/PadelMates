import datetime
from datetime import timezone as tz
from typing import Any, Dict, List, Optional, Union

import pytz
from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    PositiveInt,
    SecretStr,
    root_validator,
    validator,
)

import utils
from CONSTANTS import CLUB_SPORT_TYPES, CURRENCY

from .staff import Permissions


class ClubPermissions(Permissions):
    """Role management of clubs"""

    mobile_booking: bool


class ClubCourt(BaseModel):
    """Club Court model to validate the court data."""

    status: Optional[bool] = False
    total: Optional[int] = Field(default=0, ge=0)

    @root_validator
    def change_status_if_total_is_zero(cls, values):
        try:
            values["status"] = values["total"] > 0
            return values

        except Exception as e:
            utils.raise_exception(e=e)


class ClubCourtsNumber(BaseModel):
    """Number of courts model to validate the number of courts data.

    - Indoor Courts
    - Outdoor Courts
    - Single Courts
    - Double Courts
    """

    indoor_courts: Optional[ClubCourt]
    outdoor_courts: Optional[ClubCourt]
    single_courts: Optional[ClubCourt]
    double_courts: Optional[ClubCourt]

    courts_filter: Optional[List[str]] = []

    @root_validator
    def add_courts_filter(cls, values):
        try:
            values["courts_filter"] = [
                key
                for key, value in values.items()
                if key != "courts_filter" and value.status
            ]
            return values

        except Exception as e:
            utils.raise_exception(e=e)

    class Config:
        """NumberOFCourts model config."""

        schema_extra = {
            "example": {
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
                    "status": True,
                    "total": 1,
                },
            }
        }


class ClubSportsAvailable(BaseModel):
    padel: Optional[bool] = False
    tennis: Optional[bool] = False
    badminton: Optional[bool] = False
    squash: Optional[bool] = False
    pickleball: Optional[bool] = False

    sports_filter: Optional[List[str]] = []

    @root_validator
    def add_sports_filter(cls, values):
        try:
            values["sports_filter"] = [
                key for key, value in values.items() if key != "sports_filter" and value
            ]
            return values

        except Exception as e:
            utils.raise_exception(e=e)

    class Config:
        """SportsAvailable model config."""

        schema_extra = {
            "example": {
                "padel": True,
                "tennis": True,
                "badminton": True,
                "squash": True,
                "pickleball": True,
            }
        }


class ClubOpeningHoursFormat(BaseModel):
    """Start and End time for Opening Hours
    opening (str): string should be in "%H:%M" format. Example: 23:00
    closing (str): string should be in "%H:%M" format. Example: 03:31
    """

    opening: str
    closing: str

    @validator("opening", "closing")
    def validate_time_format(cls, field_value):
        try:
            dt = datetime.datetime.strptime(field_value, "%H:%M")
            hour_str = f"{dt.hour:02d}"
            minute_str = f"{dt.minute:02d}"
            return f"{hour_str}:{minute_str}"

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%H:%M'") from e

    class Config:
        """Club Opening Hours Format model config."""

        schema_extra = {
            "example": {
                "opening": "11:00",
                "closing": "12:10",
            }
        }


class ClubOpeningHours(BaseModel):
    """
    Opening hours for 7 days of the week
    - Saturday
    - Sunday
    - Monday
    - Tuesday
    - Wednesday
    - Thursday
    - Friday
    """

    sat: Optional[ClubOpeningHoursFormat]
    sun: Optional[ClubOpeningHoursFormat]
    mon: Optional[ClubOpeningHoursFormat]
    tue: Optional[ClubOpeningHoursFormat]
    wed: Optional[ClubOpeningHoursFormat]
    thu: Optional[ClubOpeningHoursFormat]
    fri: Optional[ClubOpeningHoursFormat]

    class Config:
        """Club Opening Hours model config."""

        schema_extra = {
            "example": {
                "sat": {"opening": "8:00", "closing": "23:00"},
                "sun": {"opening": "8:00", "closing": "23:00"},
                "mon": {"opening": "8:00", "closing": "23:00"},
                "tue": {"opening": "8:00", "closing": "23:00"},
                "wed": {"opening": "8:00", "closing": "23:00"},
                "thu": {"opening": "8:00", "closing": "23:00"},
                "fri": {"opening": "8:00", "closing": "23:00"},
            }
        }


class ClubAdditionalInfo(BaseModel):
    """Additional club information model to validate the club data.

    - Free Parking: bool
    - Shop: bool
    - Cafe / Restaurant: bool
    - Dressing Room: bool
    - Conference Rooms: bool
    - Handicapped: bool
    - Rental: bool
    - Other
    {
        Field: Value
    }
    """

    free_parking: Optional[bool]
    shop: Optional[bool]
    cafe_restaurant: Optional[bool]
    dressing_room: Optional[bool]
    conference_rooms: Optional[bool]
    handicapped: Optional[bool]
    rental: Optional[bool]
    other: Optional[Dict[str, bool]]

    class Config:
        """ClubAdditionalInfo model config."""

        schema_extra = {
            "example": {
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
            }
        }


class ClubLocation(BaseModel):
    """
    Club Location with Location Type and Coordinates

    - type: str
    - coordinates: List[float]
    """

    type: Optional[str] = Field(default="Point", const=True)
    coordinates: List[float] = Field(..., min_items=2, max_items=2)

    @validator("coordinates")
    def coordinates_must_be_valid(cls, v):
        longitude, latitude = v
        if longitude < -180 or longitude > 180:
            raise ValueError("Longitude must be between -180 and 180")
        if latitude < -90 or latitude > 90:
            raise ValueError("Latitude must be between -90 and 90")
        return v

    class Config:
        """
        Club Location model config
        """

        schema_extra = {
            "example": {
                "type": "Point",
                "coordinates": [12.3456, 78.9012],
            }
        }


class Contact(BaseModel):
    """Contact model to validate the contact data."""

    telephone: Optional[str]
    contact_email: Optional[EmailStr]
    website: Optional[str]
    facebook: Optional[str]
    twitter: Optional[str]


class RewardSystem(BaseModel):
    """Configurations for club reward system."""

    enable_reward_purchase: Optional[bool] = False
    provide_coins_for_club_activities: Optional[bool] = False
    provide_coins_for_location_activities: Optional[bool] = False


class RewardSystemUpdate(BaseModel):
    activate: Optional[bool]

    class Config:
        """ClubInCreateFrontend model config."""

        schema_extra = {
            "example": {
                "activate": True,
            }
        }


class ParentClubInfo(BaseModel):
    has_child_club: Optional[bool]
    allow_membership: Optional[bool]
    allow_child_credits: Optional[bool]
    stand_alone: Optional[bool]


class LevelSystem(BaseModel):
    sportType: Optional[CLUB_SPORT_TYPES]
    system: str


class BannerImagesUrl(BaseModel):
    bannerImg: Optional[str]
    bannerImgCropped: Optional[str]


class ClubBasic(BaseModel):
    """From Frontend Club Signup model to validate the club data."""

    name: str = Field(min_length=3, max_length=100)
    short_name: Optional[str]
    email: EmailStr
    phone_number: Optional[str]
    photo_url: Optional[str]
    timezone: str
    currency: CURRENCY

    address: Optional[str]
    postal_code: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    loc: ClubLocation
    location_id: Optional[str]

    parent_club_info: Optional[ParentClubInfo]
    parentClubId: Optional[str]

    about_the_hall: Optional[str]
    organisation_name: Optional[str]
    organisation_no: Optional[str]
    contact: Optional[Contact]
    email_section: Optional[str]

    default_future_booking_days: Optional[int] = 14
    opening_hours: Optional[ClubOpeningHours] = Field(
        default={
            "sat": {"opening": "00:00", "closing": "23:59"},
            "sun": {"opening": "00:00", "closing": "23:59"},
            "mon": {"opening": "00:00", "closing": "23:59"},
            "tue": {"opening": "00:00", "closing": "23:59"},
            "wed": {"opening": "00:00", "closing": "23:59"},
            "thu": {"opening": "00:00", "closing": "23:59"},
            "fri": {"opening": "00:00", "closing": "23:59"},
        }
    )
    sports_available: ClubSportsAvailable
    number_of_courts: ClubCourtsNumber
    additional_information: Optional[ClubAdditionalInfo]
    permissions: Optional[ClubPermissions] = Field(
        default=ClubPermissions(
            mobile_booking=False,
            booking=True,
            statistics=True,
            ai_analytics=True,
            my_club=True,
            community=True,
            chat=True,
        ),
        const=True,
    )
    levelSystem: Optional[List[LevelSystem]] = Field(
        default=[
            LevelSystem(sportType="PADEL", system="Ten"),
            LevelSystem(sportType="SQUASH", system="Five.Five"),
            LevelSystem(sportType="TENNIS", system="Seven"),
            LevelSystem(sportType="BADMINTON", system="Seven"),
            LevelSystem(sportType="PICKLEBALL", system="Six"),
        ]
    )
    reward_system: Optional[RewardSystem] = Field(
        default=RewardSystem(
            enable_reward_purchase=False,
            provide_coins_for_club_activities=False,
            provide_coins_for_location_activities=False,
        )
    )
    payment_methods: Optional[List[str]] = [
        "cards",
        "applePay",
        "googlePay",
        "creditPay",
    ]
    banner_images_url: Optional[List[Optional[BannerImagesUrl]]]

    class Config:
        """ClubInCreateFrontend model config."""

        schema_extra = {
            "example": {
                "name": "Club Name",
                "short_name": "clubname",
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
                "location_id": "mongodb_location_id_6598238479",
                "parent_club_info": {
                    "has_child_club": True,
                    "allow_membership": True,
                    "allow_child_credits": True,
                    "stand_alone": True,
                },
                "parentClubId": "id of the parent club",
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
                "email_section": "Custom section in confirmation mail when player books a court",
                "default_future_booking_days": 14,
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
                "payment_methods": [
                    "cards",
                    "applePay",
                    "googlePay",
                    "creditPay",
                ],
                "banner_images_url": [
                    {
                        "bannerImg": "https://example.com/images/banner.jpg",
                        "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                    },
                    {
                        "bannerImg": "https://example.com/images/banner2.jpg",
                        "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                    },
                    {
                        "bannerImg": "https://example.com/images/banner3.jpg",
                        "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                    },
                ],
            }
        }

    @validator("timezone")
    def validate_timezone_string(cls, v):
        try:
            pytz.timezone(v)
        except pytz.exceptions.UnknownTimeZoneError as e:
            raise ValueError("Invalid timezone string") from e

        return v


class GetClubInfo(BaseModel):
    name: Optional[str]
    short_name: Optional[str]
    email: Optional[EmailStr]
    phone_number: Optional[str]
    photo_url: Optional[str]
    timezone: Optional[str]
    currency: Optional[CURRENCY]

    address: Optional[str]
    postal_code: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    loc: Optional[ClubLocation]
    location_id: Optional[str]
    location_name: Optional[str]

    parent_club_info: Optional[ParentClubInfo]
    parentClubId: Optional[str]

    about_the_hall: Optional[str]
    organisation_name: Optional[str]
    organisation_no: Optional[str]
    contact: Optional[Contact]
    email_section: Optional[str]

    opening_hours: Optional[ClubOpeningHours]
    sports_available: Optional[ClubSportsAvailable]
    number_of_courts: Optional[ClubCourtsNumber]
    additional_information: Optional[Optional[ClubAdditionalInfo]]
    no_of_followers: Optional[int]

    permissions: Optional[ClubPermissions] = Field(
        default=ClubPermissions(
            mobile_booking=False,
            booking=True,
            statistics=True,
            ai_analytics=True,
            my_club=True,
            community=True,
            chat=True,
        )
    )
    levelSystem: Optional[List[LevelSystem]]
    reward_system: Optional[RewardSystem] = Field(
        default=RewardSystem(
            enable_reward_purchase=False,
            provide_coins_for_club_activities=False,
            provide_coins_for_location_activities=False,
        )
    )
    payment_methods: Optional[List[str]]

    class Config:
        """ClubInCreateFrontend model config."""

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
                "location_id": "mongodb_location_id_6598238479",
                "location_name": "Padel Club location",
                "country": "Country",
                "parent_club_info": {
                    "has_child_club": True,
                    "allow_membership": True,
                    "allow_child_credits": True,
                    "stand_alone": True,
                },
                "parentClubId": "mongodb_parent_club_id",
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
                "no_of_followers": 0,
                "payment_methods": [
                    "cards",
                    "applePay",
                    "googlePay",
                    "creditPay",
                ],
            }
        }


class ClubSignup(ClubBasic):
    """From Frontend Club Signup model to validate the club data."""

    password: SecretStr

    class Config:
        """ClubSignup model config."""

        schema_extra = {
            "example": {
                "name": "Club Name",
                "email": "club@email.com",
                "password": "password",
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
                "parent_club_info": {
                    "has_child_club": True,
                    "allow_membership": True,
                    "allow_child_credits": True,
                    "stand_alone": True,
                },
                "parentClubId": "id of the parent club",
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
                "default_future_booking_days": 14,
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
                "levelSystem": [
                    {"sportType": "PADEL", "system": "TEN"},
                    {"sportType": "SQUASH", "system": "FIVE.FIVE"},
                    {"sportType": "TENNIS", "system": "SEVEN"},
                    {"sportType": "BADMINTON", "system": "SEVEN"},
                    {"sportType": "PICKLEBALL", "system": "SIX"},
                ],
                "reward_system": {
                    "enable_reward_purchase": False,
                    "provide_coins_for_club_activities": False,
                    "provide_coins_for_location_activities": False,
                },
                "banner_images_url": [
                    {
                        "bannerImg": "https://example.com/images/banner.jpg",
                        "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                    },
                    {
                        "bannerImg": "https://example.com/images/banner2.jpg",
                        "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                    },
                    {
                        "bannerImg": "https://example.com/images/banner3.jpg",
                        "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                    },
                ],
            }
        }


class UpdateClubInfo(BaseModel):
    """Club update info model to validate the club data."""

    name: Optional[str] = Field(min_length=3, max_length=100)
    email: Optional[EmailStr]
    phone_number: Optional[str]
    photo_url: Optional[str]
    timezone: Optional[str]
    currency: Optional[CURRENCY]

    address: Optional[str]
    postal_code: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    loc: Optional[ClubLocation]

    about_the_hall: Optional[str]
    organisation_name: Optional[str]
    organisation_no: Optional[str]
    contact: Optional[Contact]
    email_section: Optional[str]

    default_future_booking_days: Optional[int]
    opening_hours: Optional[ClubOpeningHours]
    sports_available: Optional[ClubSportsAvailable]
    number_of_courts: Optional[ClubCourtsNumber]
    additional_information: Optional[ClubAdditionalInfo]

    fcmToken: Optional[str]

    levelSystem: Optional[List[LevelSystem]]
    reward_system: Optional[RewardSystem]
    payment_methods: Optional[List[str]]

    parent_club_info: Optional[ParentClubInfo]
    parentClubId: Optional[str]
    default_cancellation_time_booking: Optional[int]
    banner_images_url: Optional[List[Optional[BannerImagesUrl]]]

    class Config:
        """UpdateClubInfo model config."""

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
                "default_future_booking_days": 14,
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
                "fcmToken": "fcmTokenfcmTokenfcmTokenfcmToken",
                "levelSystem": [
                    {"sportType": "PADEL", "system": "TEN"},
                    {"sportType": "SQUASH", "system": "FIVE.FIVE"},
                    {"sportType": "TENNIS", "system": "SEVEN"},
                    {"sportType": "BADMINTON", "system": "SEVEN"},
                    {"sportType": "PICKLEBALL", "system": "SIX"},
                ],
                "reward_system": {
                    "enable_reward_purchase": False,
                    "provide_coins_for_club_activities": False,
                    "provide_coins_for_location_activities": False,
                },
                "payment_methods": [
                    "cards",
                    "applePay",
                    "googlePay",
                    "creditPay",
                ],
                "parent_club_info": {
                    "has_child_club": True,
                    "allow_membership": True,
                    "allow_child_credits": True,
                    "stand_alone": True,
                },
                "parentClubId": "mongodb_parent_club_id",
                "default_cancellation_time_booking": 21600000,
                "banner_images_url": [
                    {
                        "bannerImg": "https://example.com/images/banner.jpg",
                        "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                    },
                    {
                        "bannerImg": "https://example.com/images/banner2.jpg",
                        "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                    },
                    {
                        "bannerImg": "https://example.com/images/banner3.jpg",
                        "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                    },
                ],
            }
        }


class Club(UpdateClubInfo):
    """Club model will be used to validate all the club data."""

    id: str
    email_verified: bool
    phone_number_verified: bool
    disabled: bool
    registered_at: PositiveInt
    last_login_at: Optional[PositiveInt]

    class Config:
        """Club model config."""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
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
                "email_verified": True,
                "phone_number_verified": True,
                "disabled": False,
                "registered_at": 1600000000,
                "last_login_at": 1600000000,
            }
        }


class ClubSummaryFields(BaseModel):
    id: Optional[str]
    name: str
    photo_url: Optional[str]
    timezone: Optional[str]
    currency: Optional[str]
    address: Optional[str]
    postal_code: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    loc: Optional[ClubLocation]
    permissions: Optional[ClubPermissions] = Field(
        default=ClubPermissions(
            mobile_booking=False,
            booking=True,
            statistics=True,
            ai_analytics=True,
            my_club=True,
            community=True,
            chat=True,
        )
    )

    # validator for permissions such that if id is null, permissions is set to None
    @root_validator
    def check_permissions(cls, values):
        """Check permissions."""
        if values.get("id") is None:
            values["permissions"] = None
        return values

    class Config:
        """ClubSummaryFields model config."""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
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
            }
        }


class FavouriteCenter(BaseModel):
    """Center model."""

    centerId: str
    centerName: str
    gameType: str = Field(default="padel")
    userId: str
    distanceFromUser: str = Field(default="")
    createdAt: Optional[str] = Field(
        default=datetime.datetime.now(tz.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
        + "+00:00",
        const=True,
    )
    updatedAt: Optional[str] = Field(
        default=datetime.datetime.now(tz.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]
        + "+00:00",
        const=True,
    )
    showMatches: bool = Field(default=True)
    showTournaments: bool = Field(default=True)


class OperationalStatisticsResponse(BaseModel):
    bookings_count: List[Dict[str, Union[str, float]]]
    full_matches_count: List[Dict[str, Union[str, int]]]
    full_trainings_count: List[Dict[str, Union[str, int]]]
    full_tournaments_count: List[Dict[str, Union[str, int]]]
    hottest_time_slots: List[Dict[str, Union[str, int]]]
    date_wise_activity_count_online_graph: List[Optional[Dict[str, Union[str, int]]]]
    date_wise_activity_count_offline_graph: List[Optional[Dict[str, Union[str, int]]]]
    date_wise_activity_count_combined_graph: List[Optional[Dict[str, Union[str, int]]]]
    week_day_wise_activity_count_online_graph: List[
        Optional[Dict[str, Union[str, int]]]
    ]
    week_day_wise_activity_count_offline_graph: List[
        Optional[Dict[str, Union[str, int]]]
    ]
    week_day_wise_activity_count_combined_graph: List[
        Optional[Dict[str, Union[str, int]]]
    ]
    date_wise_activity_duration_online_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    date_wise_activity_duration_offline_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    date_wise_activity_duration_combined_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    week_day_wise_activity_duration_online_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    week_day_wise_activity_duration_offline_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    week_day_wise_activity_duration_combined_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    court_wise_activity_count_online_graph: List[Optional[Dict[str, Union[str, int]]]]
    court_wise_activity_count_offline_graph: List[Optional[Dict[str, Union[str, int]]]]
    court_wise_activity_count_combined_graph: List[Optional[Dict[str, Union[str, int]]]]
    court_wise_activity_duration_online_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    court_wise_activity_duration_offline_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    court_wise_activity_duration_combined_graph: List[
        Optional[Dict[str, Union[str, int, float]]]
    ]
    total_activity_count_online: int
    total_activity_hours_online: float
    total_activity_count_offline: int
    total_activity_hours_offline: float
    total_activity_count_combined: float
    total_activity_hours_combined: float
    total_activity_hours_online_percentage: float
    total_activity_hours_offline_percentage: float
    total_activity_hours_combined_percentage: float

    class Config:
        schema_extra = {
            "date_wise_activity_count_online_graph": [{"x": "2024-05-12", "y": 10}],
            "date_wise_activity_count_offline_graph": [{"x": "2024-05-12", "y": 23}],
            "date_wise_activity_count_combined_graph": [{"x": "2024-05-12", "y": 30}],
            "week_day_wise_activity_count_online_graph": [{"x": "Sun", "y": 16}],
            "week_day_wise_activity_count_offline_graph": [{"x": "Mon", "y": 40}],
            "week_day_wise_activity_count_combined_graph": [{"x": "Tue", "y": 23}],
            "date_wise_activity_duration_online_graph": [{"x": "2024-05-12", "y": 74}],
            "date_wise_activity_duration_offline_graph": [{"x": "2024-05-12", "y": 65}],
            "date_wise_activity_duration_combined_graph": [
                {"x": "2024-05-12", "y": 23}
            ],
            "week_day_wise_activity_duration_online_graph": [{"x": "Sun", "y": 10}],
            "week_day_wise_activity_duration_offline_graph": [{"x": "Sun", "y": 20}],
            "week_day_wise_activity_duration_combined_graph": [{"x": "Sun", "y": 40}],
            "court_wise_activity_count_online_graph": [
                {"x": "6498aaa4861aea35281f3211", "y": 30}
            ],
            "court_wise_activity_count_offline_graph": [
                {"x": "6498aaa4861aea35281f3211", "y": 15}
            ],
            "court_wise_activity_count_combined_graph": [
                {"x": "6498aaa4861aea35281f3211", "y": 63}
            ],
            "court_wise_activity_duration_online_graph": [
                {"x": "6498aaa4861aea35281f3211", "y": 42}
            ],
            "court_wise_activity_duration_offline_graph": [
                {"x": "6498aaa4861aea35281f3211", "y": 32}
            ],
            "court_wise_activity_duration_combined_graph": [
                {"x": "6498aaa4861aea35281f3211", "y": 12}
            ],
            "total_activity_count_online": 12,
            "total_activity_hours_online": 23,
            "total_activity_count_offline": 30,
            "total_activity_hours_offline": 32,
            "total_activity_count_combined": 34,
            "total_activity_hours_online_percentage": 40,
            "total_activity_hours_offline_percentage": 50,
            "total_activity_hours_combined_percentage": 10,
            "bookings_count": [
                {"x": "Monday", "y": 0},
                {"x": "Tuesday", "y": 0},
                {"x": "Wednesday", "y": 0},
                {"x": "Thursday", "y": 0},
                {"x": "Friday", "y": 0},
                {"x": "Saturday", "y": 0},
                {"x": "Sunday", "y": 0},
            ],
            "full_matches_count": [
                {"x": "Monday", "y": 0},
                {"x": "Tuesday", "y": 0},
                {"x": "Wednesday", "y": 0},
                {"x": "Thursday", "y": 0},
                {"x": "Friday", "y": 0},
                {"x": "Saturday", "y": 4},
                {"x": "Sunday", "y": 0},
            ],
            "full_trainings_count": [
                {"x": "Monday", "y": 0},
                {"x": "Tuesday", "y": 0},
                {"x": "Wednesday", "y": 0},
                {"x": "Thursday", "y": 0},
                {"x": "Friday", "y": 0},
                {"x": "Saturday", "y": 0},
                {"x": "Sunday", "y": 0},
            ],
            "full_tournaments_count": [
                {"x": "Monday", "y": 0},
                {"x": "Tuesday", "y": 0},
                {"x": "Wednesday", "y": 0},
                {"x": "Thursday", "y": 0},
                {"x": "Friday", "y": 0},
                {"x": "Saturday", "y": 1},
                {"x": "Sunday", "y": 0},
            ],
            "hottest_time_slots": [
                {"x": "00:00", "y": 0},
                {"x": "00:30", "y": 0},
                {"x": "01:00", "y": 0},
                {"x": "01:30", "y": 0},
                {"x": "02:00", "y": 0},
                {"x": "02:30", "y": 0},
                {"x": "03:00", "y": 0},
                {"x": "03:30", "y": 0},
                {"x": "04:00", "y": 0},
                {"x": "04:30", "y": 0},
                {"x": "05:00", "y": 0},
                {"x": "05:30", "y": 0},
                {"x": "06:00", "y": 0},
                {"x": "06:30", "y": 0},
                {"x": "07:00", "y": 0},
                {"x": "07:30", "y": 0},
                {"x": "08:00", "y": 0},
                {"x": "08:30", "y": 0},
                {"x": "09:00", "y": 0},
                {"x": "09:30", "y": 0},
                {"x": "10:00", "y": 0},
                {"x": "10:30", "y": 0},
                {"x": "11:00", "y": 0},
                {"x": "11:30", "y": 1},
                {"x": "12:00", "y": 2},
                {"x": "12:30", "y": 2},
                {"x": "13:00", "y": 1},
                {"x": "13:30", "y": 0},
                {"x": "14:00", "y": 1},
                {"x": "14:30", "y": 0},
                {"x": "15:00", "y": 0},
                {"x": "15:30", "y": 0},
                {"x": "16:00", "y": 0},
                {"x": "16:30", "y": 0},
                {"x": "17:00", "y": 0},
                {"x": "17:30", "y": 0},
                {"x": "18:00", "y": 0},
                {"x": "18:30", "y": 0},
                {"x": "19:00", "y": 0},
                {"x": "19:30", "y": 0},
                {"x": "20:00", "y": 0},
                {"x": "20:30", "y": 0},
                {"x": "21:00", "y": 0},
                {"x": "21:30", "y": 0},
                {"x": "22:00", "y": 0},
                {"x": "22:30", "y": 0},
                {"x": "23:00", "y": 0},
            ],
        }


class FinancialStatisticsResponse(BaseModel):
    total_price: float
    bookings_total_price: float
    full_matches_total_price: float
    full_trainings_total_price: float
    full_tournaments_total_price: float
    total_online_payment: float
    total_offline_payment: float
    total_offline_payment_info: List[Optional[Dict[str, Any]]]
    total_price_percentage: str
    bookings_total_price_percentage: str
    full_matches_total_price_percentage: str
    full_trainings_total_price_percentage: str
    full_tournaments_total_price_percentage: str
    bookings_count: List[Dict[str, Union[str, float]]]
    full_matches_count: List[Dict[str, Union[str, float]]]
    full_trainings_count: List[Dict[str, Union[str, float]]]
    full_tournaments_count: List[Dict[str, Union[str, float]]]

    class Config:
        schema_extra = {
            "total_price": 600.0,
            "bookings_total_price": 0.0,
            "full_matches_total_price": 400,
            "full_trainings_total_price": 0,
            "full_tournaments_total_price": 200,
            "total_online_payment": 100,
            "total_offline_payment": 100,
            "total_offline_payment_info": [
                {"payment_service": "APPLE PAY", "amount": 10}
            ],
            "total_price_percentage": "1566.67%",
            "bookings_total_price_percentage": "0%",
            "full_matches_total_price_percentage": "40000.0%",
            "full_trainings_total_price_percentage": "0%",
            "full_tournaments_total_price_percentage": "455.56%",
            "bookings_count": [
                {"x": "Monday", "y": 0},
                {"x": "Tuesday", "y": 0},
                {"x": "Wednesday", "y": 0},
                {"x": "Thursday", "y": 0},
                {"x": "Friday", "y": 0},
                {"x": "Saturday", "y": 0},
                {"x": "Sunday", "y": 0},
            ],
            "full_matches_count": [
                {"x": "Monday", "y": 0},
                {"x": "Tuesday", "y": 0},
                {"x": "Wednesday", "y": 0},
                {"x": "Thursday", "y": 0},
                {"x": "Friday", "y": 0},
                {"x": "Saturday", "y": 4},
                {"x": "Sunday", "y": 0},
            ],
            "full_trainings_count": [
                {"x": "Monday", "y": 0},
                {"x": "Tuesday", "y": 0},
                {"x": "Wednesday", "y": 0},
                {"x": "Thursday", "y": 0},
                {"x": "Friday", "y": 0},
                {"x": "Saturday", "y": 0},
                {"x": "Sunday", "y": 0},
            ],
            "full_tournaments_count": [
                {"x": "Monday", "y": 0},
                {"x": "Tuesday", "y": 0},
                {"x": "Wednesday", "y": 0},
                {"x": "Thursday", "y": 0},
                {"x": "Friday", "y": 0},
                {"x": "Saturday", "y": 1},
                {"x": "Sunday", "y": 0},
            ],
        }


class OnlinePaymentResponse(BaseModel):
    transaction_id: Optional[str]
    player_name: Optional[str]
    player_email: Optional[str]
    player_phone: Optional[str]
    source_type: Optional[str]
    description: Optional[str]
    amount: Optional[str]
    status: Optional[str]
    receiptUrl: Optional[str]
    createdAt: Optional[str]

    class Config:
        schema_extra = {
            "transaction_id": "64a6f7d3018ff7fd2877d2c1",
            "player_name": "test user",
            "player_email": "abc@gmail.com",
            "player_phone": "018763233423",
            "source_type": "Booking",
            "description": "Booked court of Club Hamza: July 5, 2023 at 7:31 PM",
            "amount": "100.00 SEK",
            "status": "PAYMENT_SUCCESS",
            "receiptUrl": "url",
            "createdAt": "2023-07-05 19:31:41.232000",
        }


class CombinedPaymentResponse(BaseModel):
    doc_id: Optional[str]
    player_name: Optional[str]
    player_email: Optional[str]
    player_phone: Optional[str]
    source_type: Optional[str]
    description: Optional[str]
    amount: Optional[str]
    currency: Optional[str]
    status: Optional[str]
    payment_medium: Optional[str]
    receiptUrl: Optional[str]
    join_status: Optional[str]
    payment_info: Optional[List[Dict]]
    createdAt: Optional[str]
    createdAt_ms: Optional[int] = Field(default=None, alias="createdAt_ms")
    offline_receipt_url: Optional[str]
    combined_receipt_url: Optional[str]

    @validator("createdAt_ms", pre=True, always=True)
    def calculate_createdAt_ms(cls, v, values):
        createdAt = values.get("createdAt")
        if createdAt:
            datetime_object = datetime.datetime.strptime(createdAt, "%Y-%m-%d %H:%M:%S")
            return utils.UTC_to_ms(datetime_object)
        return None

    class Config:
        schema_extra = {
            "transaction_id": "64a6f7d3018ff7fd2877d2c1",
            "player_name": "test user",
            "player_email": "abc@gmail.com",
            "player_phone": "018763233423",
            "source_type": "Booking",
            "description": "Booked court of Club Hamza: July 5, 2023 at 7:31 PM",
            "amount": "100.00",
            "currency": "SEK",
            "status": "PAYMENT_SUCCESS",
            "receiptUrl": "url",
            "offline_receipt_url": "url",
            "combined_receipt_url": "url",
            "createdAt": "2023-07-05 19:31:41.232000",
        }


class FinancialActivityStatisticsResponse(BaseModel):
    total_online_payment: float
    total_online_payments_diff_percentage: str
    total_online_booking_payments: float
    total_online_booking_payments_diff_percentage: str
    total_online_tournament_payments: float
    total_online_tournament_payments_diff_percentage: str
    total_online_training_payments: float
    total_online_training_payments_diff_percentage: str
    total_online_match_payments: float
    total_online_match_payments_diff_percentage: str
    total_online_series_payment: float
    total_online_series_payment_diff_percentage: str

    total_offline_payments: float
    total_offline_payments_diff_percentage: str
    total_offline_booking_payments: float
    total_offline_booking_payments_diff_percentage: str
    total_offline_tournament_payments: float
    total_offline_tournament_payments_diff_percentage: str
    total_offline_training_payments: float
    total_offline_training_payments_diff_percentage: str
    total_offline_match_payments: float
    total_offline_match_payments_diff_percentage: str

    total_combined_payments: float
    total_combined_payments_diff_percentage: str
    total_combined_booking_payments: float
    total_combined_booking_payments_diff_percentage: str
    total_combined_tournament_payments: float
    total_combined_tournament_payments_diff_percentage: str
    total_combined_training_payments: float
    total_combined_training_payments_diff_percentage: str
    total_combined_match_payments: float
    total_combined_match_payments_diff_percentage: str
    total_offline_payment_info: List[Optional[Dict[str, Any]]]
    total_previous_period_subscription_amount: int
    total_current_subscription_amount: int
    total_subscription_diff_percentage: str
    membership_subscription: List[Dict[str, Union[str, float]]]
    total_followers: int
    total_member: int
    currency: str

    class Config:
        schema_extra = {
            "total_online_payment": 10090.50,
            "total_online_payments_diff_percentage": "40.0%",
            "total_online_booking_payments": 200.00,
            "total_online_booking_payments_diff_percentage": "30.00%",
            "total_online_tournament_payments": 300.50,
            "total_online_tournament_payments_diff_percentage": "-50%",
            "total_online_training_payments": 450.00,
            "total_online_training_payments_diff_percentage": "70%",
            "total_online_match_payments": 600.00,
            "total_online_match_payments_diff_percentage": "80%",
            "total_online_series_payment": 300.00,
            "total_online_series_payment_diff_percentage": "-90%",
            "total_offline_payments": 234.00,
            "total_offline_payments_diff_percentage": "25%",
            "total_offline_booking_payments": 342.000,
            "total_offline_booking_payments_diff_percentage": "-23%",
            "total_offline_tournament_payments": 2451.00,
            "total_offline_tournament_payments_diff_percentag": "42%",
            "total_offline_training_payments": 1123.00,
            "total_offline_training_payments_diff_percentage": "33%",
            "total_offline_match_payments": 592.00,
            "total_offline_match_payments_diff_percentage": "23%",
            "total_combined_payments": 5123.00,
            "total_combined_payments_diff_percentage": "87%",
            "total_combined_booking_payments": 945.00,
            "total_combined_booking_payments_diff_percentage": "34%",
            "total_combined_tournament_payments": 4235.00,
            "total_combined_tournament_payments_diff_percenta": "19%",
            "total_combined_training_payments": 523.00,
            "total_combined_training_payments_diff_percentage": "34%",
            "total_combined_match_payments": 4231.00,
            "total_combined_match_payments_diff_percentage": "34%",
            "total_offline_payment_info": [
                {"payment_service": "APPLE PAY", "amount": 10}
            ],
            "total_previous_period_subscription_amount": 100,
            "total_current_subscription_amount": 100,
            "total_subscription_diff_percentage": "23%",
            "membership_subscription": [
                {"x": "membership_name 1", "y": 2},
                {"x": "membership name 2", "y": 3},
            ],
            "total_followers": 50,
            "total_member": 20,
            "currency": "SEK",
        }
