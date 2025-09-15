from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, PositiveInt, SecretStr


class Permissions(BaseModel):
    """Role management of staffs"""

    booking: bool
    statistics: bool
    ai_analytics: bool
    my_club: bool
    community: bool
    chat: bool


class CreateStaff(BaseModel):
    """CreateStaff model to add an employee of a club."""

    name: str = Field(min_length=3, max_length=100)
    email: EmailStr
    club_id: str
    permissions: Permissions

    class Config:
        """CreateStaff model config."""

        schema_extra = {
            "example": {
                "name": "Staff 1",
                "email": "staff@email.com",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "permissions": {
                    "booking": True,
                    "statistics": False,
                    "ai_analytics": False,
                    "my_club": True,
                    "community": False,
                    "chat": False,
                },
            }
        }


class StaffSignup(CreateStaff):
    """StaffSignup model to add an employee of a club."""

    password: SecretStr

    class Config:
        """StaffSignup model config."""

        schema_extra = {
            "example": {
                "name": "Staff 1",
                "email": "staff@gmail.com",
                "password": "password",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "permissions": {
                    "booking": True,
                    "statistics": False,
                    "ai_analytics": False,
                    "my_club": True,
                    "community": False,
                    "chat": False,
                },
            }
        }


class Staff(CreateStaff):
    """Staff model to validate all staff data of a club."""

    id: str
    email_verified: bool
    phone_number_verified: bool
    disabled: bool
    registered_at: PositiveInt
    last_login_at: Optional[PositiveInt]
    created_by: str

    class Config:
        """Staff model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "id": "a9a83ryh3h9f498fu409tgu40t",
                "name": "Obaidul Quader",
                "email": "staff@email.com",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "email_verified": True,
                "phone_number_verified": False,
                "disabled": False,
                "registered_at": 1620000000,
                "last_login_at": 1620000000,
                "permissions": {
                    "booking": True,
                    "statistics": False,
                    "ai_analytics": False,
                    "my_club": True,
                    "community": False,
                    "chat": False,
                },
            }
        }


class GetStaff(BaseModel):
    id: str = Field(default_factory=str, alias="_id")
    name: str
    email: EmailStr
    club_id: str
    created_by: Optional[str]
    permissions: Permissions

    class Config:
        """GetStaff model config."""

        schema_extra = {
            "example": {
                "_id": "a9a83ryh3h9f498fu409tgu40t",
                "name": "Obaidul Quader",
                "email": "staff@gmail.com",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "created_by": "a9d7f6asd87fgsd87fyts",
                "permissions": {
                    "booking": True,
                    "statistics": False,
                    "ai_analytics": True,
                    "my_club": False,
                    "community": False,
                    "chat": False,
                },
            }
        }


class GetAllStaff(BaseModel):
    """GetStaff model to get an employee of a club."""

    staffs: List[GetStaff]

    class Config:
        """GetStaff model config."""

        schema_extra = {
            "example": {
                "staffs": [
                    {
                        "_id": "a9a83ryh3h9f498fu409tgu40t",
                        "name": "Obaidul Quader",
                        "email": "staff@gmail.com",
                        "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "permissions": {
                            "booking": True,
                            "statistics": False,
                            "ai_analytics": True,
                            "my_club": False,
                            "community": False,
                            "chat": False,
                        },
                    },
                    {
                        "_id": "a9a83asdfaerf498fu409tgu40t",
                        "name": "Obaidul",
                        "email": "obaidul@gmail.com",
                        "club_id": "asdfeufje30fjh30hf03h",
                        "created_by": "a9d7f6asd87fgsd87fyts",
                        "permissions": {
                            "booking": True,
                            "statistics": False,
                            "ai_analytics": True,
                            "my_club": False,
                            "community": False,
                            "chat": False,
                        },
                    },
                ]
            }
        }


class UpdateStaff(BaseModel):
    """UpdateStaff model to update an employee of a club."""

    name: Optional[str] = Field(min_length=3, max_length=100)
    email: Optional[EmailStr]
    permissions: Optional[Permissions]

    class Config:
        """UpdateStaff model config."""

        schema_extra = {
            "example": {
                "name": "Staff 1",
                "email": "staff@email.com",
                "permissions": {
                    "booking": True,
                    "statistics": False,
                    "ai_analytics": True,
                    "my_club": True,
                    "community": False,
                    "chat": False,
                },
            }
        }


class StaffNames(BaseModel):
    """Helper to Fetch all staffs with their ID"""

    id: str = Field(default_factory=str, alias="_id")
    name: str


class GetStaffNames(BaseModel):
    """GetStaffNames model for dropdown menus."""

    staffs: List[StaffNames]

    class Config:
        """GetStaffNames model config."""

        schema_extra = {
            "example": {
                "staffs": [
                    {
                        "_id": "a9a83ryh3h9f498fu409tgu40t",
                        "name": "Obaidul Quader",
                    },
                    {
                        "_id": "a9aadwwf498fu409tgu40t",
                        "name": "Quader",
                    },
                ]
            }
        }
