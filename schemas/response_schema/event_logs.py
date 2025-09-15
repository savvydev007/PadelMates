from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, validator

from CONSTANTS import EVENT_LOG_SOURCE_TYPE, EVENT_LOG_TYPE, EVENT_LOG_USER_TYPE
from utils import UTC_to_ms


class EventUserDetails(BaseModel):
    user_type: Optional[EVENT_LOG_USER_TYPE]
    user_mongo_id: Optional[str]
    user_firebase_id: Optional[str]
    user_email: Optional[str]
    user_phone: Optional[str]
    user_name: Optional[str]
    user_photo: Optional[str]
    activity_join_id: Optional[str] = None

    @validator("user_mongo_id", pre=True)
    def convert_user_mongo_id(cls, v):
        if v:
            return str(v)
        return v


class EventUpdateDetail(BaseModel):
    before: Optional[Dict[str, Any]]
    after: Optional[Dict[str, Any]]


class GETEventLogResponse(BaseModel):
    club_id: str
    event_type: Optional[EVENT_LOG_TYPE]

    # source_title - activity_title for ACTIVITY, credit_package_title for CREDIT_PACKAGE
    source_title: Optional[str]
    # source_id - activity_record_id for ACTIVITY, credit_package_id for CREDIT_PACKAGE
    source_id: Optional[str]
    # source_type - activity_type for ACTIVITY
    source_type: Optional[EVENT_LOG_SOURCE_TYPE]
    # source_sub_type - activity_sub_type for ACTIVITY | Book Court category | match_type | training_type | tournament_type
    source_sub_type: Optional[str]

    activity_join_id: Optional[str]

    user_type: Optional[EVENT_LOG_USER_TYPE]  # Responsible user
    user_mongo_id: Optional[str]  # Responsible user
    user_firebase_id: Optional[str]  # Responsible user
    user_email: Optional[str]  # Responsible user
    user_phone: Optional[str]  # Responsible user
    user_name: Optional[str]  # Responsible user
    user_photo: Optional[str]  # Responsible user

    impacted_users_detail: List[Optional[EventUserDetails]] = []
    update_detail: Optional[EventUpdateDetail]

    description: Optional[str]
    createdAt: Optional[datetime]
    createdAt_ms: Optional[int] = Field(default=None, alias="createdAt_ms")
    v: Optional[int] = 0

    @validator("createdAt_ms", pre=True, always=True)
    def calculate_createdAt_ms(cls, v, values):
        createdAt = values.get("createdAt")
        if createdAt:
            return UTC_to_ms(createdAt)
        return None

    class Config:
        schema_extra = {
            "example": {
                "club_id": "5f0c0d4d0f5e4d0b8f6b8b4f",
                "event_type": "ACTIVITY_CREATE",
                "source_title": "Book Court by Club Hamza",
                "source_id": "5f0c0d4d0f5e4d0b8f6b8b4f",
                "source_type": "Book Court",
                "source_sub_type": "Booking",
                "activity_join_id": None,
                "user_type": "CLUB",
                "user_mongo_id": "5f0c0d4d0f5e4d0b8f6b8b4f",
                "user_firebase_id": "r5f0c0d4d0f5e4d0b8f6b8b4f",
                "user_email": "hamzaclub@gmail.com",
                "user_phone": "1234567890",
                "user_name": "Club Hamza",
                "user_photo": "https://www.google.com/Club Hamza",
                "impacted_users_detail": [
                    {
                        "user_type": "ADMIN",
                        "user_mongo_id": "5f0c0d4d0f5e4d0b8f6b8b4f",
                        "user_firebase_id": "5f0c0d4d0f5e4d0b8f6b8b4f",
                        "user_email": "",
                        "user_phone": "1234567890",
                        "user_name": "John Doe",
                        "user_photo": "https://www.google.com",
                        "activity_join_id": None,
                    }
                ],
                "update_detail": {
                    "before": {"price": 100},
                    "after": {"price": 99},
                },
                "description": "Description",
                "createdAt": "2020-07-13T12:00:00.000Z",
                "__v": 2,
            }
        }
