from typing import Optional

from bson import ObjectId
from pydantic import BaseModel, Field
from pydantic.json import ENCODERS_BY_TYPE

ENCODERS_BY_TYPE[ObjectId] = str


class Coach(BaseModel):
    """Coach model to add coach data

    - name (str): Name of the coach
    - club_id (str): Club_id of the club that the coach belongs to
    - info (str): Info about the coach
    - photo_url (str): photo url of the coach

    """

    name: str = Field(..., min_length=3, max_length=100)
    club_id: str
    info: str = Field(..., min_length=3, max_length=5000)
    photo_url: str

    class Config:
        """Coach model config"""

        schema_extra = {
            "example": {
                "name": "John Doe",
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "info": "Padding Coach, 10 years of experience",
                "photo_url": "https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png",
            }
        }


class GetCoach(Coach):
    """GetCoach model to get coach data"""

    id: str

    class Config:
        """GetCoach model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "d8f5ta8d7fx6ad9f67sd9",
                "name": "John Doe",
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "info": "Padding Coach, 10 years of experience",
                "image_url": "https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png",
            }
        }


class UpdateCoach(BaseModel):
    """UpdateCoach model to update coach data

    - name (str): Name of the coach
    - info (str): Info about the coach
    - photo_url (str): photo url of the coach

    """

    name: Optional[str] = Field(None, min_length=3, max_length=100)
    info: Optional[str] = Field(None, min_length=3, max_length=5000)
    photo_url: Optional[str]

    class Config:
        """Coach model config"""

        schema_extra = {
            "example": {
                "name": "John Doe",
                "info": "Padding Coach, 10 years of experience",
                "photo_url": "https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png",
            }
        }
