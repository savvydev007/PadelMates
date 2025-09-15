import time
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, root_validator

import schemas
import utils
from CONSTANTS import (
    BOOKING_TYPES,
    CANCELLATION_FEE,
    COURT_TYPES,
    PAYMENT_AND_REFUND_STATUS,
    SPLIT_PAYMENT_FEE,
    SPORTS_AVAILABLE,
)
from schemas import BannerImagesUrl
from schemas.generic import ObjectIdStr


class CourtType(BaseModel):
    """CourtType model to get court type data

    - Indoor Courts
    - Outdoor Courts
    - Single Courts
    - Double Courts
    """

    indoor_courts: Optional[bool]
    outdoor_courts: Optional[bool]
    single_courts: Optional[bool]
    double_courts: Optional[bool]

    class Config:
        """CourtType model config"""

        schema_extra = {
            "example": {
                "indoor_courts": True,
                "outdoor_courts": True,
                "single_courts": True,
                "double_courts": True,
            }
        }


class ClubFilters(BaseModel):
    """ClubFilters model to get club filters data

    - sport: List of sports
    - court_type: List of court types
    """

    sport: Optional[List[SPORTS_AVAILABLE]]
    court_type: Optional[List[COURT_TYPES]]

    class Config:
        """ClubFilters model config"""

        schema_extra = {
            "example": {
                "sport": ["padel", "tennis"],
                "court_type": ["indoor_courts", "outdoor_courts"],
            }
        }


class AvailableSlots(BaseModel):
    """AvailableSlots model to get available slots data

    - club_id: id of the club
    - court_id: id of the court
    - price_list_id: id of the price list
    - start_datetime: start time of the interval in milliseconds
    - end_datetime: end time of the interval in milliseconds
    """

    club_id: str
    court_id: str
    price_list_id: str
    start_datetime: int
    end_datetime: int

    # add validator if start_datetime is less than end_datetime
    @root_validator
    def validate_datetime(cls, values):
        start_datetime = values.get("start_datetime")
        end_datetime = values.get("end_datetime")
        if start_datetime > end_datetime:
            utils.raise_exception(
                message="Start datetime should be less than end datetime",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        return values

    # add validator that interval duration should be less than 24 hours
    @root_validator
    def validate_duration(cls, values):
        start_datetime = values.get("start_datetime") + 3600000
        end_datetime = values.get("end_datetime")
        duration = end_datetime - start_datetime
        if duration > 86400000:
            utils.raise_exception(
                message="Requested interval is too long. Interval must be less than or equal to 24 hours",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        return values

    class Config:
        """AvailableSlots model config"""

        schema_extra = {
            "example": {
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "court_id": "6436697488e254903dc834df",
                "price_list_id": "64259f88811c4cb5dc275390",
                "start_datetime": 1681840800000,
                "end_datetime": 1681927199000,
            }
        }


class SlotPrice(BaseModel):
    """Model for slot price"""

    duration: int
    price: Optional[float]

    @root_validator
    def validate_duration(cls, values):
        """Root validator to ensure duration is positive"""
        duration = values.get("duration")
        if duration <= 0:
            raise ValueError("Duration must be a positive integer")
        return values

    @root_validator
    def validate_price(cls, values):
        """Root validator to ensure price is positive"""
        price = values.get("price")
        if price is not None and (not isinstance(price, (int, float)) or price < 0):
            raise ValueError("Price must be a positive decimal or None")
        return values


class AvailableSlotsResponse(BaseModel):
    """AvailableSlotsResponse model to get available slots response data

    - slot_id: id of the slot
    - price: price of the slot (list of SlotPrice objects)
    - start_datetime: start time of the interval in milliseconds
    - end_datetime: end time of the interval in milliseconds
    """

    slot_id: str
    price: Decimal
    interval_prices: List[SlotPrice]
    start_datetime: int
    end_datetime: int

    class Config:
        """AvailableSlotsResponse model config"""

        schema_extra = {
            "example": {
                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                "price": 1000,
                "interval_prices": [
                    {"duration": 60, "price": 1000},
                    {"duration": 90, "price": 1500},
                ],
                "start_datetime": 1630500000,
                "end_datetime": 1630500000,
            }
        }


class AvailableSlotsResponses(BaseModel):
    """AvailableSlotsResponses model to get list of available slots response data"""

    available_slots: List[AvailableSlotsResponse]

    class Config:
        """AvailableSlotsResponses model config"""

        schema_extra = {
            "example": {
                "available_slots": [
                    {
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                        "price": 1000,
                        "interval_prices": [
                            {"duration": 60, "price": 1000},
                            {"duration": 90, "price": 1500},
                        ],
                        "start_datetime": 1630500000,
                        "end_datetime": 1630500000,
                    },
                    {
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                        "price": 2000,
                        "interval_prices": [
                            {"duration": 60, "price": 1000},
                            {"duration": 90, "price": 1500},
                        ],
                        "start_datetime": 1630500000,
                        "end_datetime": 1630500000,
                    },
                ]
            }
        }


class SlotAvailable(BaseModel):
    """SlotAvailable model to check if slot available or not"""

    is_slot_available: bool

    class Config:
        """SlotAvailable model config"""

        schema_extra = {"example": {"is_slot_available": True}}


class AllCourtsSlotPricesResponse(schemas.GetCourtForAvailableSlots):
    """AllCourtsSlotPricesResponse model to get list of all courts slot prices response data"""

    available_slots: List[AvailableSlotsResponse]

    class Config:
        """AllCourtsSlotPricesResponse model config"""

        schema_extra = {
            "example": {
                "_id": "d8f5ta8d7fx6ad9f67sd9",
                "name": "Court 1",
                "sport": {
                    "padel": True,
                    "tennis": True,
                    "badminton": True,
                    "squash": True,
                    "pickleball": True,
                },
                "indoor": True,
                "double": True,
                "slot_duration": [60, 90, 120],
                "max_space_inbetween_bookings": 0,
                "slot_min_distance": 0,
                "sport_type": "PADEL",
                "available_slots": [
                    {
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                        "price": 1000,
                        "interval_prices": [
                            {"duration": 60, "price": 1000},
                            {"duration": 90, "price": 1500},
                        ],
                        "start_datetime": 1630500000,
                        "end_datetime": 1630500000,
                    },
                    {
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                        "price": 2000,
                        "interval_prices": [
                            {"duration": 60, "price": 1000},
                            {"duration": 90, "price": 1500},
                        ],
                        "start_datetime": 1630500000,
                        "end_datetime": 1630500000,
                    },
                ],
            }
        }


class PlayerBookCourt(BaseModel):
    """Book a court by player

    - created_by: id of creator
    - total_price: price for booking
    - discount: discount percentage
    - code: if they apply a code
    - info: if they provide a info
    - court_id: chosen court_id
    - start_datetime: start time in milliseconds
    - stop_datetime: end time in milliseconds
    - booking_type: default NORMAL
    - player_activity_id: player aactivity id
    - open_match: open match info
    """

    total_price: float
    amount: Optional[Decimal]
    discount: float = 0
    code: Optional[str]
    discount_code: Optional[str]
    info: Optional[str]
    transaction_id: Optional[str]
    payment_status: PAYMENT_AND_REFUND_STATUS
    court_ids: List[ObjectIdStr]
    players: List[str] = []
    start_datetime: int
    stop_datetime: int
    booking_type: Optional[BOOKING_TYPES] = "NORMAL"
    player_activity_id: Optional[str] = None
    open_match: Optional[Dict] = None

    # Add validator to check if start_datetime is greater than 14 days of current datetime
    @root_validator
    def validate_start_time_duration_and_players(cls, values):
        if values.get("amount") is None:
            values["amount"] = Decimal(str(values.get("total_price", 0)))

        if values.get("total_price") is None:
            values["total_price"] = float(values.get("amount", 0))

        if values.get("start_datetime") and values.get("stop_datetime"):
            if (
                values.get("start_datetime")
                > int(time.time() * 1e3) + 14 * 24 * 60 * 60 * 1000
            ):
                utils.raise_exception(
                    message="Start datetime must be less than 14 days from current datetime",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )

            if (
                values.get("stop_datetime") - values.get("start_datetime")
                > 24 * 60 * 60 * 1000
            ):
                utils.raise_exception(
                    message="Booking time period must be less than 24 hrs",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )

            if len(values["players"]) > 3:
                utils.raise_exception(
                    message="Number of players other than creator must be 3 or less",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )
        return values

    class Config:
        """Player Book Court model config"""

        schema_extra: Dict[str, Any] = {
            "example": {
                "total_price": 100,
                "discount": 25,
                "code": "ABC",
                "discount_code": "ABC123",
                "info": "Test run",
                "transaction_id": "645ca11d029bb927ffa804d3",
                "payment_status": "PAYMENT_SUCCESS",
                "court_ids": ["64259ec0811c4cb5dc27538f"],
                "players": [
                    "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                    "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                ],
                "start_datetime": 1682985600000,  # Tuesday, May 2, 2023 12:00:00 AM
                "stop_datetime": 1682989200000,  # Tuesday, May 2, 2023 1:00:00 AM,
                "booking_type": "NORMAL",
            },
        }


class PlayerBookCourtResponse(BaseModel):
    """Book a court by player response

    - created_by: id of creator
    - total_price: price for booking
    - discount: discount percentage
    - code: door code
    - info: if they provide a info
    - court_id: chosen court
    - start_datetime: start time in milliseconds
    - stop_datetime: end time in milliseconds
    - activity_record_ids: activity_record_ids of the booking

    """

    id: str
    created_by: str
    total_price: float
    amount: Optional[Decimal]
    discount: float = 0
    code: Optional[str]
    info: Optional[str]
    court_ids: List[str]
    start_datetime: int
    stop_datetime: int
    activity_record_ids: List[str]

    class Config:
        """Player Book Court Response model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "set466eb6e56w4wb35w45y",
                "created_by": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                "total_price": 100,
                "discount": 25,
                "code": "ABC",
                "info": "Test run",
                "court_ids": ["64259ec0811c4cb5dc27538f"],
                "start_datetime": 1682985600000,  # Tuesday, May 2, 2023 12:00:00 AM
                "stop_datetime": 1682989200000,  # Tuesday, May 2, 2023 1:00:00 AM
                "activity_record_ids": ["set466eb6e56w4wb35w45y"],
            },
        }


class PlayerBookCourtResponses(BaseModel):
    """Book a court by player responses"""

    booked_courts: List[PlayerBookCourtResponse]

    class Config:
        """Player Book Court Responses model config"""

        schema_extra = {
            "example": {
                "booked_courts": [
                    {
                        "_id": "set466eb6e56w4wb35w45y",
                        "created_by": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                        "total_price": 100,
                        "discount": 25,
                        "code": "ABC",
                        "info": "Test run",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "start_datetime": 1682985600000,  # Tuesday, May 2, 2023 12:00:00 AM
                        "stop_datetime": 1682989200000,  # Tuesday, May 2, 2023 1:00:00 AM
                        "activity_record_ids": ["set466eb6e56w4wb35w45y"],
                    },
                    {
                        "_id": "set466eb6e56w4wb35w45y",
                        "created_by": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                        "total_price": 100,
                        "discount": 25,
                        "code": "ABC",
                        "info": "Test run",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "start_datetime": 1682989200000,  # Tuesday, May 2, 2023 1:00:00 AM
                        "stop_datetime": 1682992800000,  # Tuesday, May 2, 2023 2:00:00 AM
                        "activity_record_ids": ["set466eb6e56w4wb35w45y"],
                    },
                ],
            },
        }


class FilteredClubResponse(BaseModel):
    """Filtered club response"""

    id: Optional[str]
    name: Optional[str]
    short_name: Optional[str]
    photo_url: Optional[str]

    sports_available: Optional[schemas.ClubSportsAvailable]
    number_of_courts: Optional[schemas.ClubCourtsNumber]

    timezone: Optional[str]
    currency: Optional[str]
    address: Optional[str]
    postal_code: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    about_the_hall: Optional[str]

    loc: Optional[schemas.ClubLocation]
    distance_in_km: Optional[float]
    following: Optional[bool] = False
    gameType: Optional[str]
    mongodb_id: Optional[str]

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
    cancellation_fee: Optional[float] = 1
    split_payment_fee: Optional[float] = 1
    banner_images_url: Optional[List[Optional[BannerImagesUrl]]]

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
        """Filtered Club Response model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "set466eb6e56w4wb35w45y",
                "name": "Club A",
                "photo_url": "https://www.google.com",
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
                        "status": True,
                        "total": 1,
                    },
                },
                "timezone": "Asia/Singapore",
                "address": "123 ABC Street",
                "postal_code": "123456",
                "city": "Singapore",
                "state": "Singapore",
                "country": "Singapore",
                "loc": {"type": "Point", "coordinates": [90, 24]},
                "distance_in_km": 0.0,
                "following": True,
                "permissions": {
                    "booking": True,
                    "statistics": True,
                    "ai_analytics": True,
                    "my_club": True,
                    "community": True,
                    "chat": True,
                },
                "banner_images_url": [
                    {
                        "bannerImg": "https://example.com/images/banner.jpg",
                        "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                    }
                ],
            }
        }


class FilteredClubResponses(BaseModel):
    """Filtered club responses"""

    filtered_clubs: List[FilteredClubResponse]

    class Config:
        """Filtered Club Responses model config"""

        schema_extra = {
            "example": {
                "filtered_clubs": [
                    {
                        "_id": "set466eb6e56w4wb35w45y",
                        "name": "Club A",
                        "photo_url": "https://www.google.com",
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
                                "status": True,
                                "total": 1,
                            },
                        },
                        "timezone": "Asia/Singapore",
                        "address": "123 ABC Street",
                        "postal_code": "123456",
                        "city": "Singapore",
                        "state": "Singapore",
                        "country": "Singapore",
                        "loc": {"type": "Point", "coordinates": [90, 24]},
                        "distance_in_km": 0.0,
                        "following": True,
                        "permissions": {
                            "booking": True,
                            "statistics": True,
                            "ai_analytics": True,
                            "my_club": True,
                            "community": True,
                            "chat": True,
                        },
                    },
                    {
                        "_id": "set466eb6e56w4wb35w45y",
                        "name": "Club A",
                        "photo_url": "https://www.google.com",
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
                                "status": True,
                                "total": 1,
                            },
                        },
                        "timezone": "Asia/Singapore",
                        "address": "123 ABC Street",
                        "postal_code": "123456",
                        "city": "Singapore",
                        "state": "Singapore",
                        "country": "Singapore",
                        "loc": {"type": "Point", "coordinates": [90, 24]},
                        "distance_in_km": 0.0,
                        "following": True,
                        "permissions": {
                            "booking": True,
                            "statistics": True,
                            "ai_analytics": True,
                            "my_club": True,
                            "community": True,
                            "chat": True,
                        },
                    },
                ]
            }
        }


class SearchedNearbyClubResponses(BaseModel):
    """Searched nearby club responses"""

    total_clubs: int
    searched_clubs: List[FilteredClubResponse]

    class Config:
        """Searched Nearby Club Responses model config"""

        schema_extra = {
            "example": {
                "total_clubs": 23,
                "searched_clubs": [
                    {
                        "_id": "set466eb6e56w4wb35w45y",
                        "name": "Club A",
                        "photo_url": "https://www.google.com",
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
                                "status": True,
                                "total": 1,
                            },
                        },
                        "timezone": "Asia/Singapore",
                        "currency": "SEK",
                        "address": "123 ABC Street",
                        "postal_code": "123456",
                        "city": "Singapore",
                        "state": "Singapore",
                        "country": "Singapore",
                        "loc": {"type": "Point", "coordinates": [90, 24]},
                        "distance_in_km": 0.0,
                        "following": True,
                        "permissions": {
                            "booking": True,
                            "statistics": True,
                            "ai_analytics": True,
                            "my_club": True,
                            "community": True,
                            "chat": True,
                        },
                    },
                    {
                        "_id": "set466eb6e56w4wb35w45y",
                        "name": "Club A",
                        "photo_url": "https://www.google.com",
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
                                "status": True,
                                "total": 1,
                            },
                        },
                        "timezone": "Asia/Singapore",
                        "currency": "SEK",
                        "address": "123 ABC Street",
                        "postal_code": "123456",
                        "city": "Singapore",
                        "state": "Singapore",
                        "country": "Singapore",
                        "loc": {"type": "Point", "coordinates": [90, 24]},
                        "distance_in_km": 0.0,
                        "following": True,
                        "permissions": {
                            "booking": True,
                            "statistics": True,
                            "ai_analytics": True,
                            "my_club": True,
                            "community": True,
                            "chat": True,
                        },
                    },
                ],
            }
        }


class SearchedClubResponse(BaseModel):
    """Searched club response"""

    id: Optional[str]
    name: Optional[str]
    photo_url: Optional[str]

    sports_available: Optional[schemas.ClubSportsAvailable]
    number_of_courts: Optional[schemas.ClubCourtsNumber]

    timezone: Optional[str]
    currency: Optional[str]
    address: Optional[str]
    postal_code: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]

    loc: Optional[schemas.ClubLocation]
    about_the_hall: Optional[str]

    class Config:
        """Searched Club Response model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "set466eb6e56w4wb35w45y",
                "name": "Club A",
                "photo_url": "https://www.google.com",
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
                        "status": True,
                        "total": 1,
                    },
                },
                "timezone": "Asia/Singapore",
                "address": "123 ABC Street",
                "postal_code": "123456",
                "city": "Singapore",
                "state": "Singapore",
                "country": "Singapore",
                "loc": {"type": "Point", "coordinates": [90, 24]},
                "about_the_hall": "This is a test run",
            }
        }


class SearchedClubResponses(BaseModel):
    """Searched club responses"""

    total_clubs: int
    searched_clubs: List[SearchedClubResponse]

    class Config:
        """Searched Club Responses model config"""

        schema_extra = {
            "example": {
                "total_clubs": 23,
                "searched_clubs": [
                    {
                        "_id": "set466eb6e56w4wb35w45y",
                        "name": "Club A",
                        "photo_url": "https://www.google.com",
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
                                "status": True,
                                "total": 1,
                            },
                        },
                        "timezone": "Asia/Singapore",
                        "currency": "SEK",
                        "address": "123 ABC Street",
                        "postal_code": "123456",
                        "city": "Singapore",
                        "state": "Singapore",
                        "country": "Singapore",
                        "loc": {"type": "Point", "coordinates": [90, 24]},
                        "about_the_hall": "This is a test run",
                    },
                    {
                        "_id": "set466eb6e56w4wb35w45y",
                        "name": "Club A",
                        "photo_url": "https://www.google.com",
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
                                "status": True,
                                "total": 1,
                            },
                        },
                        "timezone": "Asia/Singapore",
                        "currency": "SEK",
                        "address": "123 ABC Street",
                        "postal_code": "123456",
                        "city": "Singapore",
                        "state": "Singapore",
                        "country": "Singapore",
                        "loc": {"type": "Point", "coordinates": [90, 24]},
                        "about_the_hall": "This is a test run",
                    },
                ],
            }
        }


class AllActivityPlayerResponse(BaseModel):
    """All activity player response"""

    activity_id: str
    activity: str
    activity_record_id: str
    tournament_type: Optional[str]
    start_datetime: Optional[int]
    stop_datetime: int
    title: Optional[str]
    min_level: int
    max_level: int
    no_of_players: Optional[int]
    current_no_of_players: Optional[int]
    payment_per_person: int
    discount: Optional[float]
    court_info: List[Dict[str, str]]
    is_booked: Optional[bool] = Field(default=True, const=True)
    players: Optional[List[Dict[str, Any]]]

    # add root validator that makes no_of_players to 4 if activity is Match
    @root_validator
    def check_no_of_players(cls, values):
        if values.get("activity") == "Match":
            values["no_of_players"] = 4
        return values

    class Config:
        """AllActivityPlayerResponse model config"""

        fields = {"activity_id": {"alias": "_id"}}


class Slot(BaseModel):
    courtName: str
    courtId: str
    slotId: str
    duration: int
    price: float
    startDatetime: str
    endDatetime: str
    startTime: str
    endTime: str
    startTimestamp: int
    endTimestamp: int


class AllCourtsSlotPricesV2Response(BaseModel):
    allSlots: List[Slot]
    uniqueStartTimes: List[int]
    originalCourts: List[dict]

    class Config:
        schema_extra = {
            "example": {
                "allSlots": [
                    {
                        "courtName": "Court 1",
                        "slotId": "64bf78489e977ba087ad86f7",
                        "duration": 60,
                        "price": 10.0,
                        "startDatetime": "2024-03-31T00:00:00",
                        "endDatetime": "2024-03-31T01:00:00",
                        "startTime": "00:00",
                        "endTime": "01:00",
                        "startTimestamp": 1711843200000,
                        "endTimestamp": 1711846800000,
                    },
                    # Add other slot objects here...
                ],
                "uniqueStartTimes": [
                    1711843200000,
                    1711846800000,
                    # Add other unique start times here...
                ],
                "originalCourts": [
                    # Add original courts data here...
                ],
            }
        }
