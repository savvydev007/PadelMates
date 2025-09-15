from typing import List, Optional

from pydantic import BaseModel

from schemas.generic import ObjectIdStr


class POSTReScheduleMatch(BaseModel):
    newBookingId: ObjectIdStr

    class Config:
        schema_extra = {
            "example": {
                "newBookingId": "649ad9d7108f6dfce8199f41",
            }
        }


class GetRescheduleOption(BaseModel):
    bookingId: str
    start_datetime: str
    end_datetime: str
    courtId: str
    courtName: Optional[str]

    class Config:
        """Court model config"""

        schema_extra = {
            "example": {
                "bookingId": "5555",
                "start_datetime": "111460",
                "end_datetime": "112999",
                "courtId": "123",
                "courtName": "Test 1",
            }
        }


class GetRescheduleoptions(BaseModel):
    availableTimes: List[GetRescheduleOption]

    class Config:
        schema_extra = {
            "example": {
                "availableTimes": [
                    {
                        "bookingId": "5555",
                        "start_datetime": "111460",
                        "end_datetime": "112999",
                        "courtId": "123",
                        "courtName": "Test 1",
                    },
                    {
                        "bookingId": "6666",
                        "start_datetime": "121460",
                        "end_datetime": "122999",
                        "courtId": "456",
                        "courtName": "Test 2",
                    },
                ],
            }
        }


class POSTScheduleMatchWithoutBooking(BaseModel):
    start_datetime: int

    class Config:
        schema_extra = {
            "example": {
                "start_datetime": 111460,
            }
        }
