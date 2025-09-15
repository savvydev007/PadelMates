from typing import List, Optional

from bson import ObjectId
from pydantic import BaseModel, Field, PositiveInt
from pydantic.json import ENCODERS_BY_TYPE

from CONSTANTS import PAYMENT_AND_REFUND_STATUS
from schemas.follower import FollowerMemberships
from schemas.generic import ObjectIdStr

ENCODERS_BY_TYPE[ObjectId] = str


class PlayerMembershipInfo(BaseModel):
    """PlayerMembershipInfo model to get player membership info

    - player_id (str): ID of the player
    - birth_date (int): Social Security Number of the player
    - phone_number (int): Phone number of the player
    - address (str): Address of the player
    - postal_no (int): Postal number of the player
    - county (str): county of the player
    - country (str): Country of the player
    """

    player_id: str = Field(..., max_length=256)
    birth_date: str = Field(..., max_length=12)
    phone_number: str = Field(..., max_length=50)
    address: str = Field(..., max_length=200)
    postal_no: str = Field(..., max_length=50)
    county: str = Field(..., max_length=100)
    country: str = Field(..., max_length=100)

    class Config:
        """PlayerMembershipInfo model config"""

        schema_extra = {
            "example": {
                "player_id": "d8f5ta8d7fx6ad9f67sd9",
                "birth_date": "2022-02-02",
                "phone_number": "123456789",
                "address": "Calle 123",
                "postal_no": "12345",
                "county": "Barcelona",
                "country": "Spain",
            }
        }


class GetPlayerMembershipInfo(PlayerMembershipInfo):
    """GetPlayerMembershipInfo model to get player membership info"""

    id: str

    class Config:
        """GetPlayerMembershipInfo model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "id": "d8f5ta8d7fx6ad9f67sd9",
                "player_id": "d8f5ta8d7fx6ad9f67sd9",
                "birth_date": "2022-02-02",
                "phone_number": "123456789",
                "address": "Calle 123",
                "postal_no": "12345",
                "county": "Barcelona",
                "country": "Spain",
            }
        }


class UpdatePlayerMembershipInfo(BaseModel):
    """UpdatePlayerMembershipInfo model to update player membership info

    - birth_date (int): Social Security Number of the player
    - phone_number (int): Phone number of the player
    - address (str): Address of the player
    - postal_no (int): Postal number of the player
    - county (str): county of the player
    - country (str): Country of the player
    """

    birth_date: str = Field(..., max_length=12)
    phone_number: str = Field(..., max_length=50)
    address: str = Field(..., max_length=200)
    postal_no: str = Field(..., max_length=50)
    county: str = Field(..., max_length=100)
    country: str = Field(..., max_length=100)

    class Config:
        """UpdatePlayerMembershipInfo model config"""

        schema_extra = {
            "example": {
                "birth_date": "2022-02-02",
                "phone_number": "123456789",
                "address": "Calle 123",
                "postal_no": "12345",
                "county": "Barcelona",
                "country": "Spain",
            }
        }


class AddPlayerToMembership(PlayerMembershipInfo):
    """AddPlayerToMembership model to add player to membership"""

    club_id: str
    membership_id: ObjectIdStr
    subscription_id: Optional[ObjectIdStr]
    following: Optional[bool]
    payment_status: Optional[PAYMENT_AND_REFUND_STATUS]
    next_payment: Optional[PositiveInt]

    class Config:
        """AddPlayerToMembership model config"""

        schema_extra = {
            "example": {
                "player_id": "d8f5ta8d7fx6ad9f67sd9",
                "birth_date": 123456789,
                "phone_number": 123456789,
                "address": "Calle 123",
                "postal_no": 12345,
                "county": "Barcelona",
                "country": "Spain",
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "membership_id": "d8f5ta8d7fx6ad9f67sd9",
                "following": True,
                "payment_status": "PAYMENT_SUCCESS",
                "next_payment": 1600000000000,
                "subscription_id": "d8f5ta8d7fx6ad9f67sd9",
            }
        }


class MembershipInvite(BaseModel):
    name: Optional[str] = ""
    club_name: Optional[str] = ""
    discount: Optional[float] = 0
    information: Optional[str] = ""


class MembershipDetail(BaseModel):
    """MembershipDetail model to store information about each membership

    - membership_id (str): ID of the membership
    - start_date (datetime): Start date of the membership
    - end_date (datetime): End date of the membership
    """

    membership_id: ObjectIdStr
    subcription_id: Optional[ObjectIdStr] = None
    start_datetime: int
    end_datetime: int

    class Config:
        """MembershipDetail model config"""

        schema_extra = {
            "example": {
                "membership_id": "m8n5ta8d7fx6ad9f67sd9",
                "start_datetime": 1685491200000,
                "end_datetime": 1685498400000,
            }
        }


class ClubPlayerMemberships(BaseModel):
    """ClubPlayerMemberships model to store club and player membership details

    - club_id (str): ID of the club
    - player_id (str): ID of the player
    - memberships (List[MembershipDetail]): List of memberships the player is part of
    """

    club_id: str = Field(..., max_length=256)
    player_id: str = Field(..., max_length=256)
    memberships: List[FollowerMemberships] = []

    class Config:
        """ClubPlayerMemberships model config"""

        schema_extra = {
            "example": {
                "club_id": "LK73zGkfoCT3caPVphiwWymV2zM2",
                "player_id": "s9wURn9pPebfeDPP6ZxMi3wYrCh1",
                "memberships": [
                    {
                        "membership_id": "m8n5ta8d7fx6ad9f67sd9",
                        "start_datetime": 1685491200000,
                        "end_datetime": 1685498400000,
                    }
                ],
            }
        }
