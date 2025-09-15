from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

from bson import Decimal128, ObjectId
from pydantic import BaseModel, Field, root_validator
from pydantic.json import ENCODERS_BY_TYPE

from CONSTANTS import (
    ACTIVITY_TYPE,
    CATEGORY,
    MATCH_TYPE,
    PAYMENT_AND_REFUND_AND_SUBSCRIPTION_STATUS,
    PAYMENT_TYPE,
    TOURNAMENT_TYPE,
    TRAINING_TYPE,
    USER_TYPE,
)
from schemas.booking import Cancellation, Recurrent, TrainingTypeInfo
from schemas.generic import ObjectIdStr
from utils import raise_exception

ENCODERS_BY_TYPE[ObjectId] = str


class BookCourtTemplate(BaseModel):
    """Book a court

    - activity: activity type
    - category: can be created by club.
    - creator_type: Optional[USER_TYPE]
    - created_by: id of creator
    - managed_by: id of manager
    - total_price: price for booking
    - discount: discount percentage
    - code: if they apply a code
    - info: if they provide a info
    - court_ids: chosen courts
    - recurrent: Recurrent
    - level: level for league division
    - sub_level: sub_level for league division
    """

    activity: ACTIVITY_TYPE
    category: CATEGORY
    creator_type: Optional[USER_TYPE]
    created_by: Optional[str]
    managed_by: Optional[str]
    title: Optional[str]
    total_price: float = Field(..., deprecated=True)
    amount: Optional[float]
    discount: float = 0
    code: Optional[str]
    info: Optional[str] = Field(None, max_length=1000)
    payment_status: Optional[PAYMENT_AND_REFUND_AND_SUBSCRIPTION_STATUS] = "PENDING"
    court_ids: List[str]
    cancellation: Optional[Cancellation]
    recurrent: Recurrent
    level: Optional[float]
    sub_level: Optional[str]
    divisionId: Optional[str]
    seasonId: Optional[str]

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("amount") is None:
                values["amount"] = values.get("total_price", 0)

            if values.get("total_price") is None:
                values["total_price"] = float(values.get("amount", 0) or 0)

        except Exception as e:
            raise_exception(e=e)
        return values

    @root_validator
    def player_number_validator(cls, values):
        try:
            if (
                values.get("cancellation", None) is not None
                and "min_no_player" in values["cancellation"]
                and values["cancellation"].min_no_player > values["no_of_players"]
            ):
                raise ValueError(
                    "Minimum numvber of players cannot be greater than total number of players."
                )
            return values

        except Exception as e:
            raise_exception(e=e)


class BookMatchTemplate(BaseModel):
    """Book a match

    - activity: ACTIVITY_TYPE
    - court_ids: List[str]
    - match_type: MATCH_TYPE
    - creator_type: Optional[USER_TYPE]
    - created_by: Optional[str]
    - managed_by: str
    - min_level: int
    - max_level: int
    - total_price: int
    - discount: float = 0
    - payment: str
    - payment_per_person: int
    - code: str
    - group_id: str
    - info: Optional[str]
    - recurrent: Recurrent (status false by default for match)

    """

    activity: ACTIVITY_TYPE
    court_ids: List[str]
    match_type: MATCH_TYPE
    creator_type: Optional[USER_TYPE]
    created_by: Optional[str]
    managed_by: Optional[str]
    title: Optional[str]
    min_level: float
    max_level: float
    total_price: float = Field(..., deprecated=True)
    amount: Optional[float]
    discount: float = 0
    payment: PAYMENT_TYPE
    individual_amount: Optional[float]
    payment_per_person: float = Field(..., deprecated=True)
    member_price: Optional[float]
    code: Optional[str]
    group_id: Optional[str]
    info: Optional[str] = Field(None, max_length=1000)
    recurrent: Recurrent
    cancellation: Optional[Cancellation]

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("amount") is None:
                values["amount"] = values.get("total_price", 0)

            if values.get("total_price") is None:
                values["total_price"] = float(values.get("amount", 0) or 0)

            if values.get("individual_amount") is None:
                values["individual_amount"] = values.get("payment_per_person", 0)

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(
                    values.get("individual_amount", 0) or 0
                )

        except Exception as e:
            raise_exception(e=e)
        return values

    @root_validator
    def player_number_validator(cls, values):
        try:
            if (
                values.get("cancellation", None) is not None
                and "min_no_player" in values["cancellation"]
                and values["cancellation"].min_no_player > values["no_of_players"]
            ):
                raise ValueError(
                    "Minimum numvber of players cannot be greater than total number of players."
                )
            return values

        except Exception as e:
            raise_exception(e=e)


class BookTrainingTemplate(BaseModel):
    """Book for training

    - activity: ACTIVITY_TYPE
    - court_ids: List[str]
    - training_type: Literal["Group", "Personal", "Course"]
    - creator_type: Optional[USER_TYPE]
    - coach_id: str
    - created_by: Optional[str]
    - managed_by: str
    - min_level: int
    - max_level: int
    - no_of_players: int
    - cancellation_time: int (x milliseconds until book time)
    - code: str
    - auto_cancel_time: int
    - auto_cancel_person: int
    - payment_per_person: int
    - title: str
    - description: str
    - chat_id: str
    - recurrent: Recurrent

    """

    activity: ACTIVITY_TYPE
    court_ids: List[ObjectIdStr]
    training_type: TRAINING_TYPE
    training_type_info: Optional[TrainingTypeInfo]
    creator_type: Optional[USER_TYPE]
    coach_id: Optional[ObjectIdStr]
    created_by: Optional[str]
    managed_by: Optional[str]
    min_level: float
    max_level: float
    no_of_players: int
    code: Optional[str] = Field(max_length=12)
    cancellation: Cancellation
    individual_amount: Optional[float]
    payment_per_person: float = Field(..., deprecated=True)
    member_price: Optional[float]
    payment: PAYMENT_TYPE
    title: str = Field(None, max_length=500)
    description: Optional[str] = Field(None, max_length=1000)
    chat_id: Optional[str]
    group_id: Optional[str]
    recurrent: Recurrent
    hidden: bool = Field(default=False)

    @root_validator
    def check_decimal_value(cls, values):
        try:
            if values.get("individual_amount") is None:
                values["individual_amount"] = values.get("payment_per_person", 0)

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(
                    values.get("individual_amount", 0) or 0
                )

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def player_number_validator(cls, values):
        try:
            if values["cancellation"].min_no_player > values["no_of_players"]:
                raise ValueError(
                    "The minimum players for auto-cancel can't be more than the total players"
                )
            return values

        except Exception as e:
            raise_exception(e=e)


class BookTournamentTemplate(BaseModel):
    """Book for tournament

    - activity: ACTIVITY_TYPE
    - court_ids: List[str]
    - tournament_type: TOURNAMENT_TYPE
    - creator_type: Optional[USER_TYPE]
    - title: str
    - created_by: Optional[str]
    - managed_by: str
    - min_level: int
    - max_level: int
    - no_of_players: int
    - number_of_points: int
    - number_of_rounds: Optional[int]
    - code: str
    - private_code: str
    - cancellation: Cancellation
    - payment: str
    - payment_per_person: int
    - private_tournament: bool
    - group_id: str
    - description: str
    - chat_id: str
    - qr_code: str
    - recurrent: Recurrent

    """

    activity: ACTIVITY_TYPE
    court_ids: List[ObjectIdStr]
    tournament_type: TOURNAMENT_TYPE
    creator_type: Optional[USER_TYPE]
    title: str = Field(max_length=500)
    created_by: Optional[str]
    managed_by: Optional[str]
    min_level: float
    max_level: float
    no_of_players: int
    number_of_points: int
    number_of_rounds: Optional[int]
    code: Optional[str] = Field(max_length=12)
    private_code: Optional[str] = Field(None, max_length=12)
    cancellation: Cancellation
    payment: str
    individual_amount: Optional[float]
    payment_per_person: float = Field(..., deprecated=True)
    member_price: Optional[float]
    private_tournament: bool
    group_id: Optional[str]
    description: Optional[str] = Field(None, max_length=1000)
    chat_id: Optional[str]
    qr_code: Optional[str]
    recurrent: Recurrent

    @root_validator
    def check_decimal_value(cls, values):
        try:
            if values.get("individual_amount") is None:
                values["individual_amount"] = values.get("payment_per_person", 0)

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(
                    values.get("individual_amount", 0) or 0
                )

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def player_number_validator(cls, values):
        try:
            if "cancellation" not in values.keys():
                return values
            if values["cancellation"].min_no_player > values["no_of_players"]:
                raise ValueError(
                    "The minimum players for auto-cancel can't be more than the total players"
                )
            if values["tournament_type"] not in ["Team Mexicano", "Team Americano"]:
                assert (
                    values["no_of_players"] % 4 == 0
                ), "Number of players/teams must be a multiple of 4."
            else:
                assert (
                    values["no_of_players"] % 2 == 0
                ), "Number of players/teams must be a multiple of 2."
        except Exception as e:
            raise_exception(e=e)
        return values

    @root_validator
    def remove_number_of_rounds_field_in_americano(cls, values):
        try:
            if (
                values.get("tournament_type") in ["Americano", "Team Americano"]
                and values["no_of_players"]
            ):
                values["number_of_rounds"] = values["no_of_players"] - 1
        except Exception as e:
            raise_exception(e=e)
        return values


class BookTemplate(BaseModel):
    """ """

    template_id: Optional[str] = None
    club_id: str
    name: str
    activity_info: Dict

    @root_validator
    def valid_name_check(cls, values):
        try:
            assert (
                values.get("name").strip() != ""
            ), "Please provide a valid template name."
        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """Book Template model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
                        "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "name": "Template-1",
                        "activity_info": {
                            "activity": "Book Court",
                            "category": "player booking",
                            "creator_type": "clubs",
                            "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                            "managed_by": "6431218c4eb075671ee34102",
                            "total_price": 100,
                            "discount": 10,
                            "code": "ABC",
                            "info": "Test run for creating non recurrent Book Court",
                            "court_ids": ["64259ec0811c4cb5dc27538f"],
                            "recurrent": {"status": False},
                        },
                    },
                },
                "Recurrent": {
                    "value": {
                        "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "name": "Template-1",
                        "activity_info": {
                            "activity": "Book Court",
                            "category": "player booking",
                            "creator_type": "clubs",
                            "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                            "managed_by": "6431218c4eb075671ee34102",
                            "total_price": 100,
                            "discount": 10,
                            "code": "ABC",
                            "info": "Test run for creating recurrent Book Court",
                            "court_ids": ["64259ec0811c4cb5dc27538f"],
                            "recurrent": {
                                "status": True,
                                "end_datetime": 1682877599000,  # 2023-04-30T23:59:59 GMT+6
                                "repeat_every": 1,
                                "repeat_days": {
                                    "sat": False,
                                    "sun": False,
                                    "mon": False,
                                    "tue": True,
                                    "wed": False,
                                    "thu": False,
                                    "fri": False,
                                },
                            },
                        },
                    }
                },
            }
        }
