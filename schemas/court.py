from typing import List, Optional

from bson import ObjectId
from pydantic import BaseModel, Field, root_validator
from pydantic.json import ENCODERS_BY_TYPE

from CONSTANTS import CLUB_SPORT_TYPES, MAX_SPACE_INBETWEEN_BOOKINGS, SLOT_DURATION
from utils import raise_exception

ENCODERS_BY_TYPE[ObjectId] = str


class Sport(BaseModel):
    """Sport model to add sport data

    - padel (bool): Padel sport
    - tennis (bool): Tennis sport
    - badminton (bool): Badminton sport
    - squash (bool): Squash sport
    - pickleball (bool): Pickleball sport
    - other (bool): Other sport
    """

    padel: Optional[bool] = False
    tennis: Optional[bool] = False
    badminton: Optional[bool] = False
    squash: Optional[bool] = False
    pickleball: Optional[bool] = False
    other: Optional[bool] = False

    class Config:
        """Sport model config"""

        schema_extra = {
            "example": {
                "padel": True,
                "tennis": True,
                "badminton": True,
                "squash": True,
                "pickleball": True,
                "other": True,
            }
        }


class Court(BaseModel):
    """Court model to add coach data

    - name (str): Name of the court
    - club_id (str): Club_id of the club that the court belongs to
    - sport (Sport): Info about the court
    - indoor (bool): Indoor court
    - double (bool): Double court
    """

    name: str = Field(..., min_length=3, max_length=100)
    club_id: str
    sport: Sport
    indoor: bool
    double: bool
    club_only: bool
    slot_duration: Optional[List[int]] = SLOT_DURATION
    sport_type: Optional[CLUB_SPORT_TYPES] = "PADEL"
    max_space_inbetween_bookings: Optional[int] = MAX_SPACE_INBETWEEN_BOOKINGS
    slot_min_distance: Optional[int] = 0

    @root_validator
    def check_time_values(cls, values):
        try:
            if values.get("slot_duration", None) is not None:
                for item in values["slot_duration"]:
                    assert item % 30 == 0, "Slot durations are multiples of 30."
        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """Court model config"""

        schema_extra = {
            "example": {
                "name": "Court 1",
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "sport": {
                    "padel": True,
                    "tennis": True,
                    "badminton": True,
                    "squash": True,
                    "pickleball": True,
                    "other": True,
                },
                "indoor": True,
                "double": True,
                "club_only": False,
                "slot_duration": [60, 90, 120],
                "sport_type": "PADEL",
                "max_space_inbetween_bookings": 0,
                "slot_min_distance": 0,
            }
        }


class GetCourt(BaseModel):
    """GetCourt model to get court data"""

    id: str
    name: Optional[str]
    club_id: Optional[str]
    sport: Optional[Sport]
    indoor: Optional[bool]
    double: Optional[bool]
    club_only: Optional[bool]
    slot_duration: Optional[List[int]]
    sport_type: Optional[CLUB_SPORT_TYPES]
    max_space_inbetween_bookings: Optional[int]
    slot_min_distance: Optional[int]

    class Config:
        """GetCourt model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "d8f5ta8d7fx6ad9f67sd9",
                "name": "Court 1",
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "sport": {
                    "padel": True,
                    "tennis": True,
                    "badminton": True,
                    "squash": True,
                    "pickleball": True,
                    "other": True,
                },
                "indoor": True,
                "double": True,
                "club_only": False,
                "slot_duration": [60, 90, 120],
                "sport_type": "PADEL",
                "max_space_inbetween_bookings": 0,
                "slot_min_distance": 0,
            }
        }


class GetSingleCourt(BaseModel):
    """GetCourt model to get court data"""

    name: Optional[str]
    club_id: Optional[str]
    sport: Optional[Sport]
    indoor: Optional[bool]
    double: Optional[bool]
    club_only: Optional[bool] = False
    slot_duration: Optional[List[int]]
    sport_type: Optional[CLUB_SPORT_TYPES]
    max_space_inbetween_bookings: Optional[int]
    slot_min_distance: Optional[int]

    class Config:
        """GetCourt model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "name": "Court 1",
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "sport": {
                    "padel": True,
                    "tennis": True,
                    "badminton": True,
                    "squash": True,
                    "pickleball": True,
                    "other": True,
                },
                "indoor": True,
                "double": True,
                "club_only": False,
                "slot_duration": [60, 90, 120],
                "sport_type": "PADEL",
                "max_space_inbetween_bookings": 0,
                "slot_min_distance": 0,
            }
        }


class UpdateCourt(BaseModel):
    """UpdateCourt model to update court data"""

    name: Optional[str] = Field(min_length=3, max_length=100)
    sport: Optional[Sport]
    indoor: Optional[bool]
    double: Optional[bool]
    club_only: Optional[bool]
    slot_duration: Optional[List[int]]
    sport_type: Optional[CLUB_SPORT_TYPES]
    max_space_inbetween_bookings: Optional[int]
    slot_min_distance: Optional[int]

    @root_validator
    def check_time_values(cls, values):
        try:
            if values.get("slot_duration", None) is not None:
                for item in values["slot_duration"]:
                    assert item % 30 == 0, "Slot durations are multiples of 30."
        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """UpdateCourt model config"""

        schema_extra = {
            "example": {
                "name": "Court 1",
                "sport": {
                    "padel": True,
                    "tennis": True,
                    "badminton": True,
                    "squash": True,
                    "pickleball": True,
                    "other": True,
                },
                "indoor": True,
                "double": True,
                "club_only": False,
                "slot_duration": [60, 90, 120],
                "sport_type": "PADEL",
                "max_space_inbetween_bookings": 0,
                "slot_min_distance": 0,
            }
        }


class GetCourtForAvailableSlots(BaseModel):
    """Court model to add coach data

    - name (str): Name of the court
    - sport (Sport): Info about the court
    - indoor (bool): Indoor court
    - double (bool): Double court
    """

    id: str
    name: Optional[str]
    sport_type: Optional[CLUB_SPORT_TYPES]
    future_booking_days: Optional[int]
    max_space_inbetween_bookings: Optional[int]
    slot_min_distance: Optional[int]
    slot_duration: Optional[List[int]]
    sport: Optional[Sport]
    indoor: Optional[bool]
    double: Optional[bool]
    club_only: Optional[bool]
    payment_methods: Optional[List[str]]

    class Config:
        """GetCourtForAvailableSlots model config"""

        fields = {"id": {"alias": "_id"}}

        schema_extra = {
            "example": {
                "_id": "d8f5ta8d7fx6ad9f67sd9",
                "name": "Court 1",
                "sport_type": "PADEL",
                "future_booking_days": 15,
                "slot_duration": [60, 90, 120],
                "max_space_inbetween_bookings": 0,
                "slot_min_distance": 0,
                "sport": {
                    "padel": True,
                    "tennis": True,
                    "badminton": True,
                    "squash": True,
                    "pickleball": True,
                },
                "indoor": True,
                "double": True,
                "club_only": False,
            }
        }
