from typing import List, Optional

from pydantic import BaseModel, EmailStr

from schemas.generic import ObjectIdStr


class GuestUserInfo(BaseModel):
    """Base Model for Guest users"""

    id: ObjectIdStr
    name: str
    club_id: str
    phone_number: Optional[str]
    date_of_birth: Optional[int]
    email: Optional[EmailStr]
    activity_record_ids: List[str]

    class Config:
        """
        Config for GuestUserInfo
        """

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "65a7b8fc58f94d8424175988",
                "name": "Guest Player name",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "phone_number": "+25552652622",
                "date_of_birth": 8955542264,
                "email": "example@gmai.com",
                "activity_record_ids": ["rjLeihzwivTpZSYQ6QvbQdWYxG13"],
            }
        }


class GuestUserSearch(BaseModel):
    guest_id: str
    name: Optional[str]
    phone_number: Optional[str]
    date_of_birth: Optional[int]
    email: Optional[EmailStr]

    class Config:
        schema_extra = {
            "example": {
                "guest_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "name": "John Doe",
                "phone_number": "+25552652622",
                "date_of_birth": 8955542264,
                "email": "example@gmai.com",
            },
        }


class UpdateGuestUserInfo(BaseModel):
    name: Optional[str]
    club_id: Optional[str]
    phone_number: Optional[str]
    date_of_birth: Optional[int]
    email: Optional[EmailStr]
    activity_record_ids: Optional[List[str]]

    class Config:
        """
        Config for GuestUserInfo
        """

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "65a7b8fc58f94d8424175988",
                "name": "Guest Player name",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "phone_number": "+25552652622",
                "date_of_birth": 8955542264,
                "email": "example@gmai.com",
                "activity_record_ids": ["rjLeihzwivTpZSYQ6QvbQdWYxG13"],
            }
        }


class CreateGuestUserInfo(BaseModel):
    name: str
    club_id: str
    phone_number: Optional[str]
    date_of_birth: Optional[int]
    email: EmailStr
    activity_record_ids: Optional[List[str]] = []

    class Config:
        """
        Config for CreateGuestUserInfo
        """

        schema_extra = {
            "example": {
                "name": "Guest Player name",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "phone_number": "+25552652622",
                "date_of_birth": 8955542264,
                "email": "example@gmai.com",
                "activity_record_ids": ["rjLeihzwivTpZSYQ6QvbQdWYxG13"],
            }
        }
