from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, root_validator

from schemas.activity_join import CreditInfo
from schemas.generic import ObjectIdStr


class GetPlayerReward(BaseModel):
    """Player Information to fetch in Reward Player Section

    - id: Follower ID
    - player_id: Player ID
    - name: Player Name
    - photo_url: Photo URL
    - level
    - rating
    - game
    - coaching
    - tournament
    - club_coin
    """

    id: str
    player_id: str
    name: str
    photo_url: Optional[str]
    level: Optional[int] = Field(default=0, ge=0)
    rating: Optional[float] = Field(default=0.0, ge=0)
    game: Optional[int] = Field(default=0, ge=0)
    coaching: Optional[int] = Field(default=0, ge=0)
    tournament: Optional[int] = Field(default=0, ge=0)
    club_coin: Optional[int] = Field(default=0, ge=0)

    class Config:
        """Extra Player model config for when we want Player Information under reward."""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "Follower_id",
                "player_id": "Player_id",
                "name": "Player Name",
                "photo_url": "https://example.com/photo.png",
                "level": 1,
                "rating": 5.5,
                "game": 0,
                "coaching": 0,
                "tournament": 0,
                "club_coin": 0,
            }
        }


class GetPlayersReward(BaseModel):
    """List Players"""

    players: List[GetPlayerReward]

    class Config:
        """Player List model config"""

        schema_extra = {
            "example": {
                "players": [
                    {
                        "_id": "Follower_id",
                        "player_id": "Player_id",
                        "name": "Player Name",
                        "photo_url": "https://example.com/photo.png",
                        "level": 1,
                        "rating": 0.0,
                        "game": 0,
                        "coaching": 0,
                        "tournament": 0,
                        "club_coin": 0,
                    },
                    {
                        "_id": "Follower_id2",
                        "player_id": "Player_id2",
                        "name": "Player Name2",
                        "photo_url": "https://example.com/photo2.png",
                        "level": 0,
                        "rating": 0.1,
                        "game": 1,
                        "coaching": 1,
                        "tournament": 1,
                        "club_coin": 1,
                    },
                ]
            }
        }


class PlayerCredit(BaseModel):
    credit: float = 0
    credit_info: List[CreditInfo]

    @root_validator
    # round up the credit to 2 decimal places
    def round_up_credit(cls, values):
        values["credit"] = round(values.get("credit", 0), 2)
        return values

    class Config:
        schema_extra = {
            "example": {
                "credit": 20,
                "credit_info": [
                    {
                        "player_id": "643cbcc073db45dd9f0408d7",
                        "club_name": "Rexie",
                        "credits": 9.0,
                        "club_id": "643cbcc073db45dd9f0408d7",
                    }
                ],
            }
        }


class AddCreditsPostRequest(BaseModel):
    """
    Request model for adding credits to a player.

    Attributes:
        transaction_id (str): Identifier of the transaction associated with the credit addition.
        credit_package_id (str): Identifier of the credit package being added.

    Config:
        schema_extra (dict): Extra information for generating OpenAPI schema documentation.
    """

    transaction_id: ObjectIdStr
    credit_package_id: ObjectIdStr

    class Config:
        schema_extra = {
            "example": {
                "transaction_id": "649b1135e0391984164760de",
                "credit_package_id": "6544d9ee71d388bafe2ba72d",
            }
        }


class SearchedPlayer(BaseModel):
    email: str
    firebase_id: str
    follower_id: str
    mongo_id: str
    name: Optional[str]
    phone: Optional[str]
    photo_url: Optional[str]
    following: bool
    membership_id: Optional[str]
    # club_coin: Optional[float]
    credit: Optional[float]
    credit_info: List[CreditInfo]
    followDate: Optional[datetime]
    unfollowDate: Optional[datetime]

    class Config:
        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "email": "player_name@email.com",
                "firebase_id": "Firebase_id",
                "follower_id": "Follower_id",
                "mongo_id": "Mongo_id",
                "name": "Player Name",
                "phone": "Phone Number",
                "photo_url": "https://example.com/photo.png",
                "following": True,
                "membership_id": "Membership_id",
                # "club_coin": 0,
                "credit": 0,
                "credit_info": [
                    {
                        "player_id": "643cbcc073db45dd9f0408d7",
                        "club_name": "Rexie",
                        "credits": 9.0,
                        "club_id": "643cbcc073db45dd9f0408d7",
                    }
                ],
            }
        }
