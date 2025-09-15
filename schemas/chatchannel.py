from datetime import datetime
from typing import List, Optional

from bson import ObjectId as BsonObjectId
from pydantic import BaseModel, Field

from CONSTANTS import CHAT_TYPE, GAME_TYPE
from utils import get_current_datetime_in_utc


class PydanticObjectId(BsonObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not BsonObjectId.is_valid(str(v)):
            raise TypeError("ObjectId required")
        return v


class Participant(BaseModel):
    # club: firebaseId, staff: firebaseId, player: mongoId
    userId: str
    name: str
    image: Optional[str]


class ChatChannel(BaseModel):
    id: PydanticObjectId
    name: str  # Training: Fri 1st Jan - 10:00 - 11:00 -- Tournament: Title of tournament
    image: Optional[str]
    gameType: Optional[GAME_TYPE]
    chatType: CHAT_TYPE = Field(default="group", const=True)
    participants: Optional[List[Participant]]

    createdAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    updatedAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    v: Optional[int] = 0

    class Config:
        """Coach model config"""

        fields = {"id": {"alias": "_id"}, "v": {"alias": "__v"}}
        schema_extra = {
            "example": {
                "name": "Private Chat",
                "chatType": "private",
                "participants": [
                    {
                        "userId": "5f88ca16579d530004a4a1ab",
                        "name": "Josef Badro",
                        "image": "",
                    },
                    {
                        "userId": "5f862c709643a216ead221bd",
                        "name": "Feras Wilson",
                        "image": "",
                    },
                ],
                "createdAt": {"$date": {"$numberLong": "1687693181991"}},
                "updatedAt": {"$date": {"$numberLong": "1687726064371"}},
                "__v": 0,
            }
        }


class ChatChannelMembers(BaseModel):
    """
    Pydantic model representing chat channel members.

    Attributes:
    - channelId (str): The ID of the chat channel.
    - userId (str): The ID of the user in the chat channel.
    - seen (bool): A flag indicating whether the user has seen the chat channel.
    - createdAt (Optional[datetime]): The datetime when the chat channel member was created
      (default is the current datetime in UTC).
    - updatedAt (Optional[datetime]): The datetime when the chat channel member was last updated
      (default is the current datetime in UTC).
    - v (Optional[int]): A version number (default is 0).

    Config:
    - fields (dict): Defines aliases for certain field names (e.g., 'id' for '_id' and 'v' for '__v').
    - schema_extra (dict): Provides an example schema for this model.
    """

    channelId: str
    userId: str
    seen: bool

    createdAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    updatedAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    v: Optional[int] = 0

    class Config:
        """ChatChannelMembers model config"""

        fields = {"id": {"alias": "_id"}, "v": {"alias": "__v"}}
        schema_extra = {
            "example": {
                "channelId": "6498277d4759fdbbc0498c3b",
                "userId": "5f88ca16579d530004a4a1ab",
                "seen": False,
                "createdAt": {"$date": {"$numberLong": "1687693181991"}},
                "updatedAt": {"$date": {"$numberLong": "1687726064371"}},
                "__v": 0,
            }
        }
