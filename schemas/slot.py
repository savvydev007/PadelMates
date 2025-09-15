import datetime
from typing import Any, Dict, List, Optional

from bson import ObjectId
from pydantic import BaseModel, Field, validator
from pydantic.json import ENCODERS_BY_TYPE

from CONSTANTS import INTERVAL, SLOT_ORIGIN, WEEKDAY

ENCODERS_BY_TYPE[ObjectId] = str


class SlotInterval(BaseModel):
    """SlotInterval model to add slot interval data
    - status (bool): Status of the slot interval
    - weekday (WEEKDAY): Day of the week
    - start_time (str): Start time of the slot interval in the format '%H:%M'
    - end_time (str): End time of the slot interval in the format '%H:%M'
    """

    status: bool
    weekday: WEEKDAY
    interval: INTERVAL
    start_time: str
    end_time: str

    @validator("start_time", "end_time")
    def validate_time_format(cls, field_value):
        try:
            dt = datetime.datetime.strptime(field_value, "%H:%M")
            hour_str = f"{dt.hour:02d}"
            minute_str = f"{dt.minute:02d}"
            return f"{hour_str}:{minute_str}"

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%H:%M'") from e

    class Config:
        """SlotInterval model config"""

        schema_extra = {
            "example": {
                "status": True,
                "weekday": "Sat",
                "interval": 1,
                "start_time": "12:30",
                "end_time": "15:30",
            }
        }


class Slot(BaseModel):
    """Slot model to add slot data

    - name (str): Name of the slot
    - club_id (str): Club ID
    - origin (SLOT_ORIGIN): Origin of the slot
    - slot (List[SlotInterval]): List of slot intervals
    """

    name: Optional[str] = Field(min_length=3, max_length=100)
    club_id: str
    origin: SLOT_ORIGIN
    slot: List[SlotInterval]

    class Config:
        """Slot model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Discount Code": {
                    "value": {
                        "name": "Slot 1",
                        "club_id": "d8f5ta8d7fx6ad9f67sd9",
                        "origin": "Discount Code",
                        "slot": [
                            {
                                "status": True,
                                "weekday": "Sat",
                                "interval": 1,
                                "start_time": "12:30",
                                "end_time": "14:30",
                            },
                            {
                                "status": True,
                                "weekday": "Sun",
                                "interval": 2,
                                "start_time": "12:30",
                                "end_time": "14:30",
                            },
                        ],
                    },
                },
                "Membership": {
                    "value": {
                        "name": "Slot 1",
                        "club_id": "d8f5ta8d7fx6ad9f67sd9",
                        "origin": "Membership",
                        "slot": [
                            {
                                "status": True,
                                "weekday": "Sat",
                                "interval": 1,
                                "start_time": "12:30",
                                "end_time": "14:30",
                            },
                            {
                                "status": True,
                                "weekday": "Sun",
                                "interval": 2,
                                "start_time": "12:30",
                                "end_time": "14:30",
                            },
                        ],
                    },
                },
                "Price Slot": {
                    "value": {
                        "name": "Slot 1",
                        "club_id": "d8f5ta8d7fx6ad9f67sd9",
                        "origin": "Price Slot",
                        "slot": [
                            {
                                "status": True,
                                "weekday": "Sat",
                                "interval": 1,
                                "start_time": "12:30",
                                "end_time": "14:30",
                            },
                            {
                                "status": True,
                                "weekday": "Sun",
                                "interval": 2,
                                "start_time": "12:30",
                                "end_time": "14:30",
                            },
                        ],
                    },
                },
            }
        }


class GetSlot(Slot):
    """GetSlot model to get slot data"""

    id: str

    class Config:
        """GetSlot model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "d8f5ta8d7fx6ad9f67sd9",
                "name": "Slot 1",
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "origin": "Price Slot",
                "slot": [
                    {
                        "status": True,
                        "weekday": "Sat",
                        "interval": 1,
                        "start_time": "12:30",
                        "end_time": "14:30",
                    },
                    {
                        "status": True,
                        "weekday": "Sun",
                        "interval": 2,
                        "start_time": "12:30",
                        "end_time": "14:30",
                    },
                ],
            }
        }


class UpdateSlot(BaseModel):
    """UpdateSlot model to update slot data"""

    name: Optional[str] = Field(None, min_length=3, max_length=100)
    slot: Optional[List[SlotInterval]]

    class Config:
        """Coach model config"""

        schema_extra = {
            "example": {
                "name": "Slot 1",
                "slot": [
                    {
                        "status": True,
                        "weekday": "Sat",
                        "interval": 1,
                        "start_time": "12:30",
                        "end_time": "14:30",
                    },
                    {
                        "status": True,
                        "weekday": "Sun",
                        "interval": 2,
                        "start_time": "12:30",
                        "end_time": "14:30",
                    },
                ],
            }
        }
