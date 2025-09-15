from typing import Dict, List, Optional

from pydantic import BaseModel, root_validator

import schemas
import utils
from CONSTANTS import CURRENCY
from schemas.club import ParentClubInfo


class CLUBLocation(BaseModel):
    type: Optional[str] = "Point"
    coordinates: List[float] = [0.0, 0.0]


class CLUBContact(BaseModel):
    telephone: Optional[str]
    contact_email: Optional[str]
    website: Optional[str]
    facebook: Optional[str]
    twitter: Optional[str]


class CLUBOpeningHoursFormat(BaseModel):
    opening: Optional[str]
    closing: Optional[str]


class CLUBOpeningHours(BaseModel):
    sat: Optional[CLUBOpeningHoursFormat]
    sun: Optional[CLUBOpeningHoursFormat]
    mon: Optional[CLUBOpeningHoursFormat]
    tue: Optional[CLUBOpeningHoursFormat]
    wed: Optional[CLUBOpeningHoursFormat]
    thu: Optional[CLUBOpeningHoursFormat]
    fri: Optional[CLUBOpeningHoursFormat]


class CLUBSportsAvailable(BaseModel):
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


class CLUBCourt(BaseModel):
    status: Optional[bool] = False
    total: Optional[int] = 0

    @root_validator
    def change_status_if_total_is_zero(cls, values):
        try:
            values["status"] = values["total"] > 0
            return values

        except Exception as e:
            utils.raise_exception(e=e)


class CLUBCourtsNumber(BaseModel):
    indoor_courts: Optional[CLUBCourt]
    outdoor_courts: Optional[CLUBCourt]
    single_courts: Optional[CLUBCourt]
    double_courts: Optional[CLUBCourt]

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


class CLUBAdditionalInfo(BaseModel):
    free_parking: Optional[bool]
    shop: Optional[bool]
    cafe_restaurant: Optional[bool]
    dressing_room: Optional[bool]
    conference_rooms: Optional[bool]
    handicapped: Optional[bool]
    rental: Optional[bool]
    other: Optional[Dict[str, bool]]


class CLUBPermissions(BaseModel):
    booking: Optional[bool] = True
    my_club: Optional[bool] = True
    statistics: Optional[bool] = True
    ai_analytics: Optional[bool] = True
    community: Optional[bool] = True
    chat: Optional[bool] = True
    mobile_booking: Optional[bool] = False


class CLUBRewardSystem(BaseModel):
    enable_reward_purchase: Optional[bool] = False
    provide_coins_for_club_activities: Optional[bool] = False
    provide_coins_for_location_activities: Optional[bool] = False


class GETClubResponse(BaseModel):
    id: Optional[str]
    short_name: Optional[str]
    name: Optional[str]
    email: Optional[str]
    phone_number: Optional[str]
    photo_url: Optional[str]
    timezone: Optional[str]
    currency: Optional[CURRENCY]

    default_future_booking_days: Optional[int]

    address: Optional[str]
    postal_code: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    loc: Optional[CLUBLocation]
    location_id: Optional[str]
    location_name: Optional[str]

    about_the_hall: Optional[str]
    organisation_name: Optional[str]
    organisation_no: Optional[str]
    contact: Optional[CLUBContact]
    email_section: Optional[str]

    opening_hours: Optional[CLUBOpeningHours]
    sports_available: Optional[CLUBSportsAvailable]
    number_of_courts: Optional[CLUBCourtsNumber]
    additional_information: Optional[Optional[CLUBAdditionalInfo]]
    no_of_followers: Optional[int]

    permissions: Optional[CLUBPermissions]
    levelSystem: Optional[List[schemas.LevelSystem]]
    reward_system: Optional[CLUBRewardSystem]

    parent_club_info: Optional[ParentClubInfo]
    parentClubId: Optional[str]
    default_cancellation_time_booking: Optional[int]
    banner_images_url: Optional[List[Optional[schemas.BannerImagesUrl]]]

    class Config:
        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "name": "Club hamza",
                "short_name": "clubhamza",
                "email": "hamzaclub@gmail.com",
                "phone_number": "+923422181128",
                "photo_url": "https://uploads.padelmates.co/images/9a5bfc09-2aac-45ce-980e-c7a9447d82e4.jpg",
                "timezone": "Europe/Stockholm",
                "currency": "SEK",
                "address": "Testing 123",
                "postal_code": "12344sdG",
                "city": "Stockholm",
                "state": "USA",
                "country": "Sweden",
                "loc": {"type": "Point", "coordinates": [90.407608, 23.811056]},
                "location_id": "64995afb38d41acbf5a95031",
                "location_name": "Club Hamza",
                "about_the_hall": "Test Account New, Specially for the testing!",
                "organisation_name": "Mates Limited                               ",
                "organisation_no": "Organisation Number",
                "contact": {
                    "telephone": None,
                    "contact_email": None,
                    "website": "",
                    "facebook": "",
                    "twitter": "",
                },
                "email_section": "Testing and updating Email",
                "opening_hours": {
                    "sat": {"opening": "00:00", "closing": "23:30"},
                    "sun": {"opening": "00:00", "closing": "20:00"},
                    "mon": {"opening": "00:00", "closing": "23:59"},
                    "tue": {"opening": "00:00", "closing": "23:30"},
                    "wed": {"opening": "00:00", "closing": "23:59"},
                    "thu": {"opening": "00:00", "closing": "23:59"},
                    "fri": {"opening": "00:00", "closing": "23:30"},
                },
                "default_future_booking_days": 7,
                "sports_available": {
                    "padel": True,
                    "tennis": True,
                    "badminton": True,
                    "squash": True,
                    "pickleball": True,
                    "sports_filter": [
                        "padel",
                        "tennis",
                        "badminton",
                        "squash",
                        "pickleball",
                    ],
                },
                "number_of_courts": {
                    "indoor_courts": {"status": True, "total": 5},
                    "outdoor_courts": {"status": True, "total": 3},
                    "single_courts": {"status": True, "total": 2},
                    "double_courts": {"status": True, "total": 12},
                    "courts_filter": [
                        "indoor_courts",
                        "outdoor_courts",
                        "single_courts",
                        "double_courts",
                    ],
                },
                "additional_information": {
                    "free_parking": True,
                    "shop": True,
                    "cafe_restaurant": True,
                    "dressing_room": True,
                    "conference_rooms": False,
                    "handicapped": True,
                    "rental": True,
                    "other": {"Kitchen1 2": True, "food": True, "Checking": True},
                },
                "no_of_followers": 81,
                "permissions": {
                    "booking": True,
                    "my_club": True,
                    "statistics": True,
                    "ai_analytics": True,
                    "community": True,
                    "chat": True,
                    "mobile_booking": True,
                },
                "levelSystem": [
                    {"sportType": "PADEL", "system": "TEN"},
                ],
                "reward_system": {
                    "enable_reward_purchase": False,
                    "provide_coins_for_club_activities": False,
                    "provide_coins_for_location_activities": False,
                },
                "parent_club_info": {
                    "has_child_club": True,
                    "allow_membership": True,
                    "allow_child_credits": True,
                    "stand_alone": True,
                },
                "parentClubId": "id of the parent club",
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
