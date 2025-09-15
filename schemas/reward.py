from typing import List, Optional

from bson import ObjectId
from pydantic import BaseModel, Field
from pydantic.json import ENCODERS_BY_TYPE

ENCODERS_BY_TYPE[ObjectId] = str


class Reward(BaseModel):
    """Reward model to add reward data

    - name (str): Name of the reward
    - info (str): Information describing the reward
    - level (int): The level of the reward
    - photo_url (str): Location of the picture representing the reward
    - status (bool): Is the reward on or off?
    - coin (int): Amount of coins the reward is worth
    """

    club_id: str
    name: str = Field(..., min_length=3, max_length=100)
    info: str = Field(..., min_length=3, max_length=500)
    level: Optional[int] = 1
    photo_url: str
    status: bool
    coin: int

    class Config:
        """Court model config"""

        schema_extra = {
            "example": {
                "club_id": "HPdj4KUbtgVs32UXyJSO1qyV21t2",
                "name": "greppelinda",
                "info": "Information about the reward product.",
                "level": 1,
                "photo_url": "Location/to/url",
                "status": True,
                "coin": 555,
            }
        }


class GetReward(Reward):
    """GetReward model to get Reward data"""

    id: str

    class Config:
        """GetReward model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "HPdj4KUbtgVs32UXyJSO1qyV21t2",
                "club_id": "HPdj4KUbtgVs32UXyJSO1qyV21t2",
                "name": "greppelinda",
                "info": "Information about the reward product.",
                "level": 1,
                "photo_url": "Location/to/url",
                "status": True,
                "coin": 555,
            }
        }


class GetRewards(BaseModel):
    """Get Rewards model to get all rewards."""

    rewards: List[GetReward]

    class Config:
        """GetRewards model config."""

        schema_extra = {
            "example": {
                "rewards": [
                    {
                        "_id": "HPdj4KUbtgVs32UXyJSO1qyV21t2",
                        "club_id": "HPdj4KUbtgVs32UXyJSO1qyV21t2",
                        "name": "greppelinda",
                        "info": "Information about the reward product.",
                        "level": 1,
                        "photo_url": "pic_url",
                        "status": False,
                        "coin": 300,
                    },
                    {
                        "_id": "d8f5ta8d7fx6ad9f67sd9",
                        "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "name": "Reward Level 2 name",
                        "info": "2 Information about the reward product.",
                        "level": 2,
                        "photo_url": "pic_url_2",
                        "status": True,
                        "coin": 1200,
                    },
                ],
            },
        }


class UpdateReward(BaseModel):
    """UpdateReward model to update court data"""

    name: Optional[str] = Field(None, min_length=3, max_length=100)
    info: Optional[str] = Field(None, min_length=3, max_length=500)
    level: Optional[int]
    photo_url: Optional[str]
    status: Optional[bool]
    coin: Optional[int]

    class Config:
        """UpdateCourt model config"""

        schema_extra = {
            "example": {
                "name": "greppelinda",
                "info": "Information about the reward product.",
                "level": 1,
                "photo_url": "Location/to/url",
                "status": True,
                "coin": 555,
            }
        }


class RewardPurchaseHistory(BaseModel):
    """UpdateReward model to update court data"""

    id: str
    club_id: str
    player_id: str
    player_name: str
    photo_url: Optional[str]
    bought_at: Optional[int]
    reward_id: str
    reward_name: Optional[str]
    coins_spent: int

    class Config:
        """Reward Purchase History model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "agdsag232434sSFEDSFSDFSDFSF",
                "club_id": "HPdj4KUbtgVs32UXyJSO1qyV21t2",
                "player_id": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                "player_name": "Nahid Player",
                "photo_url": "Location/to/url",
                "bought_at": 1682405091000,
                "reward_id": "642a7e789390202f02d81d18",
                "reward_name": "greppelinda",
                "coins_spent": "666",
            }
        }


class GetRewardPurchaseHistory(RewardPurchaseHistory):
    club_name: str


class RewardPurchaseHistoryList(BaseModel):
    """Get Rewards model to get all rewards."""

    rewards: List[GetRewardPurchaseHistory]

    class Config:
        """GetRewardPurchaseHistory List model config."""

        schema_extra = {
            "example": {
                "rewards": [
                    {
                        "_id": "agdsag232434sSFEDSFSDFSDFSF",
                        "club_id": "HPdj4KUbtgVs32UXyJSO1qyV21t2",
                        "club_name": "My Club",
                        "player_id": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                        "player_name": "Nahid Player",
                        "photo_url": "Location/to/url",
                        "bought_at": 1682405091000,
                        "reward_id": "642a7e789390202f02d81d18",
                        "reward_name": "greppelinda",
                        "coins_spent": "666",
                    },
                    {
                        "_id": "agdsag232434sSFEDSFSDFSDFSF",
                        "club_id": "HPdj4KUbtgVs32UXyJSO1qyV21t2",
                        "club_name": "My Club",
                        "player_id": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                        "player_name": "Nahid Player",
                        "photo_url": "Location/to/url",
                        "bought_at": 1682405091000,
                        "reward_id": "642a7e789390202f02d81d18",
                        "reward_name": "greppelinda",
                        "coins_spent": "666",
                    },
                ],
            },
        }


class RewardHistory(BaseModel):
    """Reward History to add reward history data" """

    club_id: str
    player_id: str
    player_name: str
    photo_url: Optional[str]
    bought_at: int
    reward_id: str
    reward_name: str

    class Config:
        """Reward History model config"""

        schema_extra = {
            "example": {
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "player_id": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                "player_name": "Nahid Player",
                "photo_url": "https://play-lh.googleusercontent.com/6UgEjh8Xuts4nwdWzTnWH8QtLuHqRMUB7dp24JYVE2xcYzq4HA8hFfcAbU-R-PC_9uA1",
                "bought_at": 1682405091000,
                "reward_id": "642a7e789390202f02d81d18",
                "reward_name": "greppelinda",
            }
        }


class GetRewardHistory(RewardHistory):
    """GetRewardHistory model to get Reward history data"""

    id: str

    class Config:
        """GetRewardHistory model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "643e4b9c2f7e6aa6ddad17ab",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "player_id": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                "player_name": "Nahid Player",
                "photo_url": "https://play-lh.googleusercontent.com/6UgEjh8Xuts4nwdWzTnWH8QtLuHqRMUB7dp24JYVE2xcYzq4HA8hFfcAbU-R-PC_9uA1",
                "bought_at": 1682405091000,
                "reward_id": "642a7e789390202f02d81d18",
                "reward_name": "greppelinda",
            }
        }


class GetRewardHistories(BaseModel):
    """Get Reward Histories model to get all reward histories."""

    histories: List[GetRewardHistory]
    total: int

    class Config:
        """GetRewardHistories model config."""

        schema_extra = {
            "example": {
                "histories": [
                    {
                        "_id": "643e4b9c2f7e6aa6ddad17ab",
                        "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "player_id": "uGJn40Ymk1ZcVWRyJONrOxVWFq82",
                        "player_name": "Nahid Player",
                        "photo_url": "https://play-lh.googleusercontent.com/6UgEjh8Xuts4nwdWzTnWH8QtLuHqRMUB7dp24JYVE2xcYzq4HA8hFfcAbU-R-PC_9uA1",
                        "bought_at": 1682405091000,
                        "reward_id": "642a7e789390202f02d81d18",
                        "reward_name": "greppelinda",
                    },
                    {
                        "_id": "643e4bbf2f7e6aa6ddad17ac",
                        "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "player_id": "PJ1qCrmq08ODFzo8rfBmHc9GHhH3",
                        "player_name": "Mohammed Rakib",
                        "photo_url": "https://play-lh.googleusercontent.com/6UgEjh8Xuts4nwdWzTnWH8QtLuHqRMUB7dp24JYVE2xcYzq4HA8hFfcAbU-R-PC_9uA1",
                        "bought_at": 1682405091000,
                        "reward_id": "642a7e789390202f02d81d18",
                        "reward_name": "greppelinda",
                    },
                ],
                "total": 123,
            },
        }
