from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, validator

from CONSTANTS import EVENT_LOG_SOURCE_TYPE, EVENT_LOG_TYPE, EVENT_LOG_USER_TYPE
from utils import UTC_to_ms, get_current_datetime_in_utc


class UserDetails(BaseModel):
    user_type: Optional[EVENT_LOG_USER_TYPE]
    user_mongo_id: Optional[str]
    user_firebase_id: Optional[str]
    user_email: Optional[str]
    user_phone: Optional[str]
    user_name: Optional[str]
    user_photo: Optional[str]
    activity_join_id: Optional[str] = None


class UpdateDetail(BaseModel):
    before: Optional[Dict[str, Any]]
    after: Optional[Dict[str, Any]]


class ClubEventLogsSchema(BaseModel):
    club_id: str
    event_type: Optional[EVENT_LOG_TYPE]

    # source_title - activity_title for ACTIVITY, credit_package_title for CREDIT_PACKAGE
    source_title: Optional[str]

    # source_id - activity_record_id for ACTIVITY, credit_package_id for CREDIT_PACKAGE
    source_id: Optional[str]

    # source_type - activity_type for ACTIVITY
    source_type: Optional[EVENT_LOG_SOURCE_TYPE]

    # source_sub_type - activity_sub_type for ACTIVITY | Book Court category
    #                   | match_type | training_type | tournament_type
    source_sub_type: Optional[str]

    activity_join_id: Optional[str]

    user_type: Optional[EVENT_LOG_USER_TYPE]  # Responsible user
    user_mongo_id: Optional[str]  # Responsible user
    user_firebase_id: Optional[str]  # Responsible user
    user_email: Optional[str]  # Responsible user
    user_phone: Optional[str]  # Responsible user
    user_name: Optional[str]  # Responsible user
    user_photo: Optional[str]  # Responsible user

    impacted_users_detail: List[Optional[UserDetails]] = Field(default_factory=list)
    update_detail: Optional[UpdateDetail]

    description: Optional[str]
    createdAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    v: Optional[int] = Field(default=2, const=True, alias="__v")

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


class ClubEventLogsSchemaResponse(BaseModel):
    club_id: str
    activity_id: Optional[str]
    activity_record_id: Optional[str]
    activity_join_id: Optional[str]
    activity_type: Optional[EVENT_LOG_SOURCE_TYPE]
    event_type: Optional[EVENT_LOG_TYPE]
    user_type: Optional[EVENT_LOG_USER_TYPE]
    user_mongo_id: Optional[str]
    user_firebase_id: Optional[str]
    user_email: Optional[str]
    user_name: Optional[str]
    user_photo: Optional[str]
    user_phone: Optional[str]
    description: Optional[str]
    impacted_users_detail: Optional[List[Optional[UserDetails]]]
    update_detail: Optional[UpdateDetail]
    createdAt: Optional[datetime]
    createdAt_ms: Optional[int] = Field(default=None, alias="createdAt_ms")
    v: Optional[int] = Field(default=0, alias="__v")

    @validator("createdAt_ms", pre=True, always=True)
    def calculate_createdAt_ms(cls, v, values):
        createdAt = values.get("createdAt")
        if createdAt:
            return UTC_to_ms(createdAt)
        return None

    class Config:
        schema_extra = {
            "example": {
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "activity_id": "657177c322e11dc862bbde71",
                "activity_record_id": "657177c398124c82b06f6854",
                "activity_type": "Tournament",
                "event_type": "ACTIVITY_CREATE",
                "user_type": "CLUB",
                "user_mongo_id": "63ff29391f7bf80002439dcb",
                "user_firebase_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "user_email": "hamzaclub@gmail.com",
                "user_name": "Nahid Hossain Jibon",
                "user_photo": "https://lh3.googleusercontent.com/a/AGNmyxaJG6wo8X9r5visoH1lRa4_Qg8pIapQO9dDe12Eig=s96-c",
                "user_phone": "01777777777",
                "description": "Event Logs Tournament - New tournament is created.",
                "impacted_users_detail": [
                    {
                        "user_type": "ADMIN",
                        "user_mongo_id": "5f0c0d4d0f5e4d0b8f6b8b4f",
                        "user_firebase_id": "5f0c0d4d0f5e4d0b8f6b8b4f",
                        "user_email": "",
                        "user_phone": "1234567890",
                        "user_name": "John Doe",
                        "user_photo": "https://www.google.com",
                    }
                ],
                "update_detail": {
                    "before": {"price": 100},
                    "after": {"price": 99},
                },
                "createdAt": datetime.utcnow(),
                "v": 0,
            }
        }
