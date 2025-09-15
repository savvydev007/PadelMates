from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional, Union

from bson import Decimal128, ObjectId
from pydantic import BaseModel, Field, root_validator
from pydantic.json import ENCODERS_BY_TYPE

from CONSTANTS import (
    ACTIVITY_TYPE,
    BOOKING_TYPES,
    CATEGORY,
    MATCH_TYPE,
    PAYMENT_AND_REFUND_AND_SUBSCRIPTION_STATUS,
    PAYMENT_TYPE,
    TOURNAMENT_TYPE,
    TRAINING_TYPE,
    USER_TYPE,
)
from schemas.generic import ObjectIdStr
from utils import raise_exception

ENCODERS_BY_TYPE[ObjectId] = str


class BannerImagesUrl(BaseModel):
    bannerImg: Optional[str]
    bannerImgCropped: Optional[str]


class Cancellation(BaseModel):
    cancellation_period: Optional[int] = Field(ge=3600000, le=259200000)
    auto_cancel_time: int = Field(ge=3600000, le=259200000)
    min_no_player: int


class Weekdays(BaseModel):
    sat: bool = False
    sun: bool = False
    mon: bool = False
    tue: bool = False
    wed: bool = False
    thu: bool = False
    fri: bool = False


class Recurrent(BaseModel):
    status: bool
    rule: Optional[str] = Field(default="")
    end_datetime: Optional[int]
    repeat_every: Optional[int] = Field(ge=1, le=10)
    repeat_days: Optional[Weekdays]

    @root_validator
    def check_recurrent_fields_status(cls, values):
        try:
            if values["status"]:
                if not values["end_datetime"]:
                    raise ValueError("end_datetime is required if status is True")
                if not values["repeat_every"]:
                    raise ValueError("repeat_every is required if status is True")
                if not values["repeat_days"]:
                    raise ValueError("repeat_days is required if status is True")
            else:
                if values["end_datetime"]:
                    raise ValueError("end_datetime is not required if status is False")
                if values["repeat_every"]:
                    raise ValueError("repeat_every is not required if status is False")
                if values["repeat_days"]:
                    raise ValueError("repeat_days is not required if status is False")
        except Exception as e:
            raise_exception(e=e)

        return values


class FeedbackInfo(BaseModel):
    get_feedback: Optional[bool] = False
    average_feedback_rating: Optional[float] = 0.0
    number_of_feedback: Optional[int] = 0


class NewActivity(BaseModel):
    club_id: str
    activity_id: str
    activity_type: ACTIVITY_TYPE
    court_ids: List[str]
    start_datetime: int
    end_datetime: int
    expire_at: Optional[datetime]
    players: Optional[List[str]] = []
    code: Optional[str]
    qt_requests: Optional[int]


class Activity(NewActivity):
    id: str
    title: Optional[str]

    class Config:
        fields = {"id": {"alias": "_id"}}


class GetActivitiy(BaseModel):
    id: str
    club_id: str
    activity_id: str
    activity_type: ACTIVITY_TYPE
    category: Optional[str]
    title: Optional[str]
    court_ids: List[str]
    court_names: List[str]
    start_datetime: int
    end_datetime: int
    current_no_of_players: Optional[int]
    no_of_players: Optional[int]
    chat_seen_status: bool
    fully_paid: Optional[bool]
    coach_id: Optional[str]
    split: Optional[bool] = None
    booking_type: Optional[str]
    player_booking: Optional[bool] = False
    sport_types: Optional[List[str]]

    # add root validator that makes no_of_players to 4 if activity_type is Match
    @root_validator
    def check_no_of_players(cls, values):
        try:
            if values["activity_type"] == "Match":
                values["no_of_players"] = 4
        except Exception as e:
            raise_exception(e=e)

        return values

    class Config:
        fields = {"id": {"alias": "_id"}}


class GetMultipleActivities(BaseModel):
    activity_records: List[GetActivitiy]

    class Config:
        schema_extra = {
            "example": {
                "activity_records": [
                    {
                        "_id": "5f8f2f4f4c4a4a4a4a4a4a4a",
                        "club_id": "5f8f2f4f4c4a4a4a4a4a4a4a",
                        "activity_id": "5f8f2f4f4c4a4a4a4a4a4a4a",
                        "court_ids": ["5f8f2f4f4c4a4a4a4a4a4a4a"],
                        "activity_type": "Book Court",
                        "category": "series game ordinary",
                        "title": "Match",
                        "created_by": "Name",
                        "start_datetime": 1600000000000,
                        "end_datetime": 1600000000000,
                        "court_names": ["Court A"],
                        "no_of_players": 4,
                        "current_no_of_players": 2,
                        "chat_seen_status": True,
                        "fully_paid": False,
                        "player_booking": False,
                        "booking": False,
                        "not_available": False,
                        "subscription": False,
                        "competition": False,
                        "other_activity": False,
                        "facility": False,
                        "series_game_ordinary": False,
                        "series_game_extra": False,
                        # "players": [
                        #     "Vwax0lAKnZVqaUabx3WHlyWtwc03",
                        #     "cUwY90XRW0XLT4Dc5BJzEmqycUH3",
                        # ],
                    }
                ]
            }
        }


class GetMultipleActivitiesRequest(BaseModel):
    coach_ids: Optional[List[ObjectIdStr]]

    class Config:
        schema_extra = {
            "example": {
                "coach_ids": ["6593f713ae5bf8c578e9ff18", "65a774d98e03153a00bb5644"]
            }
        }


class UpdateActivityRecord(BaseModel):
    court_ids: Optional[List[ObjectIdStr]]
    start_datetime: Optional[int]
    end_datetime: Optional[int]

    @root_validator
    def check_validity(cls, values):
        try:
            if (
                values.get("start_datetime") is not None
                and values["end_datetime"] is None
            ) or (
                values.get("start_datetime") is None
                and values["end_datetime"] is not None
            ):
                raise ValueError(
                    "Provide both start_datetime and end_datetime or neither."
                )
            if (
                values.get("start_datetime") is not None
                and values["end_datetime"] - values.get("start_datetime") > 86400000
            ):
                raise ValueError("Cannot book for more than 24 hours")

        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """Update activity model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Change court": {
                    "value": {"court_ids": ["64259ec0811c4cb5dc27538f"]},
                },
                "Change time": {
                    "value": {
                        "start_datetime": 1681149600000,  # 2023-04-11T00:00:00 GMT+6
                        "end_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                    }
                },
                "Change court and time": {
                    "value": {
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "start_datetime": 1681149600000,  # 2023-04-11T00:00:00 GMT+6
                        "end_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                    }
                },
            }
        }


class CancellationBooking(BaseModel):
    """Cancellation info for booking

    - cancellation_period: miliseconds time within the cancellation of the booking is allowed for a player

    """

    cancellation_period: int = Field(ge=0, le=259200000)


class BookCourt(BaseModel):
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
    - start_datetime: start time in milliseconds
    - stop_datetime: end time in milliseconds
    - recurrent: Recurrent
    - level: level for league division
    - sub_level: sub_level for league division
    - require_player_level: Optional[bool] = False
    - feedback_info: Optional[FeedbackInfo]
    - booking_type: default NORMAL
    - player_activity_id: player aactivity id
    - open_match: open match info
    """

    activity: ACTIVITY_TYPE
    category: CATEGORY
    creator_type: Optional[USER_TYPE]
    created_by: Optional[str]
    managed_by: Optional[str]
    title: Optional[str]
    total_price: float = Field(..., deprecated=True)
    amount: Optional[Decimal]
    discount: float = 0
    code: Optional[str]
    qt_requests: Optional[int]
    info: Optional[str] = Field(None, max_length=1000)
    payment_status: Optional[PAYMENT_AND_REFUND_AND_SUBSCRIPTION_STATUS] = "PENDING"
    court_ids: List[str]
    start_datetime: int
    stop_datetime: int
    recurrent: Recurrent
    level: Optional[int]
    sub_level: Optional[str]
    divisionId: Optional[str]
    seasonId: Optional[str]
    require_player_level: Optional[bool] = False
    feedback_info: Optional[FeedbackInfo]
    booking_type: Optional[BOOKING_TYPES] = "NORMAL"
    player_activity_id: Optional[str]
    open_match: Optional[Dict]
    cancellation: Optional[CancellationBooking]

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("code", None) is not None and values.get("code", "") == "":
                values["code"] = None
            if values.get("code", None) is not None and (
                values.get("code")[-1] != "#"
                or not values.get("code")[:-1].isdigit()
                or len(values.get("code")) != 5
            ):
                raise ValueError(
                    "Only codes with 4 digits ending with a # is allowed. Example: 4321#"
                )

            if values.get("amount") is None:
                values["amount"] = Decimal(str(values.get("total_price", 0)))

            if values.get("total_price") is None:
                values["total_price"] = float(values.get("amount", 0))

            # if values.get("code") is not None and not values.get("code").endswith("#"):
            #     values["code"] = ""
            if values.get("stop_datetime") - values.get("start_datetime") > 86400000:
                raise ValueError("Cannot book for more than 24 hours")

            # end datetime check
            if values.get("recurrent").status and (
                (
                    values.get("recurrent").end_datetime - values.get("start_datetime")
                )  # start time should be at least 30 minutes before end time
                < 1800000
                or (
                    values.get("stop_datetime") - values.get("start_datetime")
                )  # start time should be at least 30 minutes before stop time
                < 1800000
            ):
                raise ValueError("Bookings should be at least 30 minutes.")
            # At least 1 repeat day should be true
            if values.get("recurrent").status and not any(
                value
                for value in values.get("recurrent").dict()["repeat_days"].values()
            ):
                raise ValueError(
                    "You didn't choose any days for the recurring activity."
                )
        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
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
                        "start_datetime": 1681149600000,  # 2023-04-11T00:00:00 GMT+6
                        "stop_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                        "recurrent": {"status": False},
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "booking_type": "NORMAL",
                    },
                },
                "Recurrent": {
                    "value": {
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
                        "start_datetime": 1681149600000,  # 2023-04-11T00:00:00 GMT+6
                        "stop_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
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
                        "booking_type": "NORMAL",
                    }
                },
            }
        }


class GetBookCourt(BookCourt):
    id: str

    class Config:
        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "5f8f2f4f4c4a4a4a4a4a4a4a",
                "activity": "Book Court",
                "category": "player booking",
                "creator_type": "clubs",
                "created_by": "set466eb6e56w4wb35w45y",
                "managed_by": "6431218c4eb075671ee34102",
                "total_price": 440,
                "discount": 25,
                "code": "ABC",
                "info": "Test run",
                "court_ids": ["court_id_A_wkefugw4ic7g4c7cwf8"],
                "start_datetime": 1704067200000,
                "stop_datetime": 1704088800000,
                "require_player_level": False,
                "feedback_info": {
                    "get_feedback": False,
                    "average_feedback_rating": 0.0,
                    "number_of_feedback": 0,
                },
                "recurrent": {
                    "status": True,
                    "rule": "",
                    "end_datetime": 1709272800000,
                    "repeat_every": 3,
                    "repeat_days": {
                        "sat": False,
                        "sun": False,
                        "mon": False,
                        "tue": True,
                        "wed": False,
                        "thu": False,
                        "fri": True,
                    },
                },
            }
        }


class UpdateBookCourt(BaseModel):
    """Update a court booking

    - activity: activity type
    - category: can be created by club.
    - creator_type: Optional[USER_TYPE]
    - created_by: id of creator
    - managed_by: responsible personnel
    - total_price: price for booking
    - discount: discount percentage
    - code: if they apply a code
    - info: if they provide a info
    - court_ids: chosen courts
    - start_datetime: start time in milliseconds
    - stop_datetime: end time in milliseconds
    - recurrent: Recurrent
    - require_player_level: Optional[bool] = False
    - feedback_info: Optional[FeedbackInfo]

    """

    activity: Optional[ACTIVITY_TYPE]
    category: Optional[CATEGORY]
    creator_type: Optional[USER_TYPE]
    created_by: Optional[str]
    managed_by: Optional[str]
    amount: Optional[Decimal]
    total_price: Optional[float] = Field(..., deprecated=True)
    discount: Optional[float]
    code: Optional[str]
    info: Optional[str] = Field(None, max_length=1000)
    court_ids: Optional[List[ObjectIdStr]]
    start_datetime: Optional[int]
    stop_datetime: Optional[int]
    recurrent: Optional[Recurrent]
    require_player_level: Optional[bool] = False
    feedback_info: Optional[FeedbackInfo]
    booking_type: Optional[BOOKING_TYPES]
    player_activity_id: Optional[str]
    open_match: Optional[Dict]
    cancellation: Optional[CancellationBooking]

    @root_validator
    def check_decimal_value(cls, values):
        try:
            if values.get("amount") is None:
                values["amount"] = Decimal128(
                    Decimal(str(values.get("total_price", 0)))
                )

            if values.get("total_price") is None:
                values["total_price"] = float(values.get("amount", 0))

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_court_id_elements(cls, values):
        try:
            if not values.get("court_ids", []):
                raise ValueError("Cannot unselect all courts.")
            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("code") is not None:
                del values["code"]
            if (
                values.get("start_datetime") is None
                and values.get("stop_datetime") is None
            ):
                return values
            if (
                values.get("start_datetime") is None
                or values.get("stop_datetime") is None
            ):
                raise ValueError(
                    "Provide both start_datetime and end_datetime or neither."
                )

            if values.get("stop_datetime") - values.get("start_datetime") > 86400000:
                raise ValueError("Cannot book for more than 24 hours")

            # end datetime check
            if values.get("recurrent").status and (
                (
                    values.get("recurrent").end_datetime - values.get("start_datetime")
                )  # start time should be at least 30 minutes before end time
                < 1800000
                or (
                    values.get("stop_datetime") - values.get("start_datetime")
                )  # start time should be at least 30 minutes before stop time
                < 1800000
            ):
                raise ValueError("Bookings should be at least 30 minutes.")
            # At least 1 repeat day should be true
            if values.get("recurrent").status and not any(
                value
                for value in values.get("recurrent").dict()["repeat_days"].values()
            ):
                raise ValueError(
                    "You didn't choose any days for the recurring activity."
                )
        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
                        "activity": "Book Court",
                        "category": "player booking",
                        "creator_type": "clubs",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "643121c748f2816e12d77770",
                        "total_price": 100,
                        "discount": 10,
                        "code": "ABC",
                        "info": "Test run for creating non recurrent Book Court",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "start_datetime": 1681149600000,  # 2023-04-11T00:00:00 GMT+6
                        "stop_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                        "recurrent": {"status": False},
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                    },
                },
                "Recurrent": {
                    "value": {
                        "activity": "Book Court",
                        "category": "player booking",
                        "creator_type": "clubs",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "643121c748f2816e12d77770",
                        "total_price": 100,
                        "discount": 10,
                        "code": "ABC",
                        "info": "Test run for creating recurrent Book Court",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "start_datetime": 1681149600000,  # 2023-04-11T00:00:00 GMT+6
                        "stop_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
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
                    }
                },
            }
        }


class BookMatch(BaseModel):
    """Book a match

    - activity: ACTIVITY_TYPE
    - court_ids: List[str]
    - match_type: MATCH_TYPE
    - creator_type: Optional[USER_TYPE]
    - created_by: Optional[str]
    - managed_by: str
    - min_level: int
    - max_level: int
    - require_player_level: Optional[bool] = False
    - feedback_info: Optional[FeedbackInfo]
    - total_price: int
    - discount: float = 0
    - payment: str
    - payment_per_person: int
    - cancellation_time: int (x milliseconds until book time)
    - code: str
    - group_id: str
    - info: Optional[str]
    - start_datetime: start time in milliseconds
    - stop_datetime: end time in milliseconds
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
    require_player_level: Optional[bool] = False
    feedback_info: Optional[FeedbackInfo]
    total_price: float = Field(..., deprecated=True)
    amount: Optional[Decimal]
    discount: float = 0
    payment: PAYMENT_TYPE
    individual_amount: Optional[Decimal]
    payment_per_person: float = Field(..., deprecated=True)
    cancellation: Optional[Cancellation]
    member_price: Optional[float]
    code: Optional[str]
    qt_requests: Optional[int]
    group_id: Optional[str]
    info: Optional[str] = Field(None, max_length=1000)
    start_datetime: int
    stop_datetime: int
    recurrent: Recurrent

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("amount") is None:
                values["amount"] = Decimal(str(values.get("total_price", 0)))

            if values.get("total_price") is None:
                values["total_price"] = float(values.get("amount", 0))

            if values.get("individual_amount") is None:
                values["individual_amount"] = Decimal(
                    str(values.get("payment_per_person", 0))
                )

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(values.get("individual_amount", 0))

            if values.get("code", None) is not None and values.get("code", "") == "":
                values["code"] = None
            if values.get("code", None) is not None and (
                values.get("code")[-1] != "#"
                or not values.get("code")[:-1].isdigit()
                or len(values.get("code")) != 5
            ):
                raise ValueError(
                    "Only codes with 4 digits ending with a # is allowed. Example: 4321#"
                )

            if values.get("stop_datetime") - values.get("start_datetime") > 86400000:
                raise ValueError("Cannot book for more than 24 hours")
            # end datetime check
            if values.get("recurrent").status and (
                (
                    values.get("recurrent").end_datetime - values.get("start_datetime")
                )  # start time should be at least 30 minutes before end time
                < 1800000
                or (
                    values.get("stop_datetime") - values.get("start_datetime")
                )  # start time should be at least 30 minutes before stop time
                < 1800000
            ):
                raise ValueError("Bookings should be at least 30 minutes.")
            # At least 1 repeat day should be true
            if values.get("recurrent").status and not any(
                value
                for value in values.get("recurrent").dict()["repeat_days"].values()
            ):
                raise ValueError(
                    "You didn't choose any days for the recurring activity."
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
                and values["cancellation"].min_no_player > 4
            ):
                raise ValueError(
                    "The minimum players for auto-cancel can't be more than the total players"
                )
            return values

        except Exception as e:
            raise_exception(e=e)

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
                        "activity": "Match",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "match_type": "Double",
                        "creator_type": "clubs",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 5,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "total_price": 100,
                        "discount": 10,
                        "payment": "PAY DIRECT",
                        "payment_per_person": 25,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 0,
                        },
                        "member_price": 20,
                        "code": "ABC",
                        "group_id": "group_id_64259ec0811c4cb",
                        "info": "Test run for creating non recurrent Match",
                        "start_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                        "stop_datetime": 1681156800000,  # 2023-04-11T02:00:00 GMT+6
                        "recurrent": {"status": False},
                    },
                },
                "Recurrent": {
                    "value": {
                        "activity": "Match",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "match_type": "Double",
                        "creator_type": "clubs",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 5,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "total_price": 100,
                        "discount": 10,
                        "payment": "PAY LATER",
                        "payment_per_person": 25,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 0,
                        },
                        "member_price": 20,
                        "code": "ABC",
                        "group_id": "group_id_64259ec0811c4cb",
                        "info": "Test run for creating recurrent Match",
                        "start_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                        "stop_datetime": 1681156800000,  # 2023-04-11T02:00:00 GMT+6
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
                    }
                },
            }
        }


class GetBookMatch(BookMatch):
    id: str
    payment: Optional[str]  # type: ignore [assignment]

    class Config:
        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "activity": "Match",
                "court_ids": ["court_id_A_wkefugw4ic7g4c7cwf8"],
                "match_type": "Double",
                "creator_type": "clubs",
                "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "managed_by": "6431218c4eb075671ee34102",
                "min_level": 1,
                "max_level": 5,
                "require_player_level": False,
                "feedback_info": {
                    "get_feedback": False,
                    "average_feedback_rating": 0.0,
                    "number_of_feedback": 0,
                },
                "total_price": 440,
                "discount": 25,
                "payment": "PAY DIRECT",
                "payment_per_person": 120,
                "member_price": 20,
                "code": "ABC",
                "group_id": "alkue8oyah5s09utj",
                "info": "Test run",
                "start_datetime": 1704067200000,
                "stop_datetime": 1704088800000,
                "cancellation": {
                    "cancellation_period": 172800000,
                    "auto_cancel_time": 43200000,
                    "min_no_player": 0,
                },
                "recurrent": {
                    "status": True,
                    "rule": "",
                    "end_datetime": 1709272800000,
                    "repeat_every": 2,
                    "repeat_days": {
                        "sat": True,
                        "sun": False,
                        "mon": False,
                        "tue": False,
                        "wed": False,
                        "thu": False,
                        "fri": False,
                    },
                },
            }
        }


class UpdateBookMatch(BaseModel):
    """Book a match

    - activity: ACTIVITY_TYPE
    - court_ids: List[str]
    - match_type: MATCH_TYPE
    - creator_type: Optional[USER_TYPE]
    - created_by: Optional[str]
    - managed_by: str
    - min_level: int
    - max_level: int
    - require_player_level: Optional[bool] = False
    - feedback_info: Optional[FeedbackInfo]
    - total_price: int
    - discount: float = 0
    - payment: str
    - payment_per_person: int
    - code: str
    - group_id: str
    - info: Optional[str]
    - start_datetime: start time in milliseconds
    - stop_datetime: end time in milliseconds
    - recurrent: Recurrent (status false by default for match)

    """

    activity: Optional[ACTIVITY_TYPE]
    court_ids: Optional[List[ObjectIdStr]]
    match_type: Optional[MATCH_TYPE]
    creator_type: Optional[USER_TYPE]
    created_by: Optional[str]
    managed_by: Optional[str]
    min_level: Optional[float]
    max_level: Optional[float]
    require_player_level: Optional[bool] = False
    feedback_info: Optional[FeedbackInfo]
    total_price: Optional[float] = Field(..., deprecated=True)
    amount: Optional[Decimal]
    discount: Optional[float]
    payment: Optional[PAYMENT_TYPE]
    individual_amount: Optional[Decimal]
    payment_per_person: Optional[float] = Field(..., deprecated=True)
    cancellation: Optional[Cancellation]
    member_price: Optional[float]
    code: Optional[str]
    group_id: Optional[str]
    info: Optional[str] = Field(None, max_length=1000)
    start_datetime: Optional[int]
    stop_datetime: Optional[int]
    recurrent: Optional[Recurrent]

    @root_validator
    def check_decimal_value(cls, values):
        try:
            if values.get("amount") is None:
                values["amount"] = Decimal128(
                    Decimal(str(values.get("total_price", 0)))
                )

            if values.get("total_price") is None:
                values["total_price"] = float(values.get("amount", 0))

            if values.get("individual_amount") is None:
                values["individual_amount"] = Decimal128(
                    Decimal(str(values.get("payment_per_person", 0)))
                )

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(values.get("individual_amount", 0))

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def player_number_validator(cls, values):
        try:
            if (
                values.get("cancellation", None) is not None
                and "min_no_player" in values["cancellation"]
                and values["cancellation"].min_no_player > 4
            ):
                raise ValueError(
                    "The minimum players for auto-cancel can't be more than the total players"
                )
            return values

        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_court_id_elements(cls, values):
        try:
            if not values.get("court_ids", []):
                raise ValueError("Cannot unselect all courts.")
            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("code") is not None:
                del values["code"]
            if (
                values.get("start_datetime") is None
                and values.get("stop_datetime") is None
            ):
                return values
            if (
                values.get("start_datetime") is None
                or values.get("stop_datetime") is None
            ):
                raise ValueError(
                    "Provide both start_datetime and end_datetime or neither."
                )

            if values.get("stop_datetime") - values.get("start_datetime") > 86400000:
                raise ValueError("Cannot book for more than 24 hours")
            # end datetime check
            if values.get("recurrent").status and (
                (
                    values.get("recurrent").end_datetime - values.get("start_datetime")
                )  # start time should be at least 30 minutes before end time
                < 1800000
                or (
                    values.get("stop_datetime") - values.get("start_datetime")
                )  # start time should be at least 30 minutes before stop time
                < 1800000
            ):
                raise ValueError("Bookings should be at least 30 minutes.")
            # At least 1 repeat day should be true
            if values.get("recurrent").status and not any(
                value
                for value in values.get("recurrent").dict()["repeat_days"].values()
            ):
                raise ValueError(
                    "You didn't choose any days for the recurring activity."
                )
        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
                        "activity": "Match",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "match_type": "Double",
                        "creator_type": "clubs",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "643121c748f2816e12d77770",
                        "min_level": 1,
                        "max_level": 5,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "total_price": 100,
                        "discount": 10,
                        "payment": "PAY LATER",
                        "payment_per_person": 25,
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 0,
                        },
                        "member_price": 20,
                        "code": "ABC",
                        "group_id": "group_id_64259ec0811c4cb",
                        "info": "Test run for creating non recurrent Match",
                        "start_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                        "stop_datetime": 1681156800000,  # 2023-04-11T02:00:00 GMT+6
                        "recurrent": {"status": False},
                    },
                },
                "Recurrent": {
                    "value": {
                        "activity": "Match",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "match_type": "Double",
                        "creator_type": "clubs",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "643121c748f2816e12d77770",
                        "min_level": 1,
                        "max_level": 5,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "total_price": 100,
                        "discount": 10,
                        "payment": "PAY DIRECT",
                        "payment_per_person": 25,
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 3,
                        },
                        "member_price": 20,
                        "code": "ABC",
                        "group_id": "group_id_64259ec0811c4cb",
                        "info": "Test run for creating recurrent Match",
                        "start_datetime": 1681153200000,  # 2023-04-11T01:00:00 GMT+6
                        "stop_datetime": 1681156800000,  # 2023-04-11T02:00:00 GMT+6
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
                    }
                },
            }
        }


class TrainingTypeInfo(BaseModel):
    end_datetime: int


class BookTraining(BaseModel):
    """Book for training

    - activity: ACTIVITY_TYPE
    - court_ids: List[str]
    - training_type: Literal["Group", "Personal", "Course"]
    - training_type_info: TrainingTypeInfo
    - creator_type: Optional[USER_TYPE]
    - coach_id: str
    - created_by: Optional[str]
    - managed_by: str
    - min_level: int
    - max_level: int
    - require_player_level: Optional[bool] = False
    - feedback_info: Optional[FeedbackInfo]
    - no_of_players: int
    - cancellation_time: int (x milliseconds until book time)
    - code: str
    - auto_cancel_time: int
    - auto_cancel_person: int
    - payment_per_person: int
    - title: str
    - description: str
    - chat_id: str
    - start_datetime: int
    - stop_datetime: int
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
    require_player_level: Optional[bool] = False
    feedback_info: Optional[FeedbackInfo]
    no_of_players: int
    code: Optional[str] = Field(max_length=12)
    qt_requests: Optional[int]
    cancellation: Cancellation
    individual_amount: Optional[Decimal]
    payment_per_person: float = Field(..., deprecated=True)
    member_price: Optional[float]
    payment: PAYMENT_TYPE
    title: str = Field(None, max_length=500)
    description: Optional[str] = Field(None, max_length=1000)
    chat_id: Optional[str]
    group_id: Optional[str]
    start_datetime: int
    stop_datetime: int
    recurrent: Recurrent
    hidden: bool = Field(default=False)
    pictureUrl: Optional[str]
    banner_images_url: Optional[List[Optional[BannerImagesUrl]]]

    @root_validator
    def check_decimal_value(cls, values):
        try:
            if values.get("individual_amount") is None:
                values["individual_amount"] = Decimal(
                    str(values.get("payment_per_person", 0))
                )

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(values.get("individual_amount", 0))

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("code", None) is not None and values.get("code", "") == "":
                values["code"] = None
            if values.get("code", None) is not None and (
                values.get("code")[-1] != "#"
                or not values.get("code")[:-1].isdigit()
                or len(values.get("code")) != 5
            ):
                raise ValueError(
                    "Only codes with 4 digits ending with a # is allowed. Example: 4321#"
                )

            if values.get("stop_datetime") - values.get("start_datetime") > 86400000:
                raise ValueError("Cannot book for more than 24 hours")

            # end datetime check
            if values.get("recurrent").status and (
                (
                    values.get("recurrent").end_datetime - values.get("start_datetime")
                )  # start time should be at least 30 minutes before end time
                < 1800000
                or (
                    values.get("stop_datetime") - values.get("start_datetime")
                )  # start time should be at least 30 minutes before stop time
                < 1800000
            ):
                raise ValueError("Bookings should be at least 30 minutes.")
            # At least 1 repeat day should be true
            if values.get("recurrent").status and not any(
                value
                for value in values.get("recurrent").dict()["repeat_days"].values()
            ):
                raise ValueError(
                    "You didn't choose any days for the recurring activity."
                )
        except Exception as e:
            raise_exception(e=e)
        return values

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

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
                        "activity": "Training",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "training_type": "Group",
                        "training_type_info": {
                            "end_datetime": 1681160500000  # 2023-04-11T03:01:40 GMT+6
                        },
                        "creator_type": "clubs",
                        "coach_id": "640599daec69109fd3b5c03f",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 3,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "no_of_players": 4,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 3,
                        },
                        "payment": "PAY DIRECT",
                        "payment_per_person": 25,
                        "member_price": 20,
                        "title": "Title for training.",
                        "description": "Description for training.",
                        "chat_id": None,
                        "group_id": "group_id_64259ec0811c4cb",
                        "start_datetime": 1681156800000,  # 2023-04-11T02:00:00 GMT+6
                        "stop_datetime": 1681160400000,  # 2023-04-11T03:00:00 GMT+6
                        "recurrent": {"status": False},
                        "pictureUrl": "url",
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner2.jpg",
                                "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner3.jpg",
                                "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                            },
                        ],
                    },
                },
                "Recurrent": {
                    "value": {
                        "activity": "Training",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "training_type": "Group",
                        "training_type_info": {
                            "end_datetime": 1681160500000  # 2023-04-11T03:01:40 GMT+6
                        },
                        "creator_type": "clubs",
                        "coach_id": "640599daec69109fd3b5c03f",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 3,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "no_of_players": 4,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 3,
                        },
                        "payment": "PAY LATER",
                        "payment_per_person": 25,
                        "member_price": 20,
                        "title": "Title for training.",
                        "description": "Description for training.",
                        "chat_id": None,
                        "group_id": "group_id_64259ec0811c4cb",
                        "start_datetime": 1681156800000,  # 2023-04-11T02:00:00 GMT+6
                        "stop_datetime": 1681160400000,  # 2023-04-11T03:00:00 GMT+6
                        "pictureUrl": "url",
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
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner2.jpg",
                                "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner3.jpg",
                                "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                            },
                        ],
                    },
                },
            }
        }


class GetBookTraining(BookTraining):
    id: str
    payment: Optional[str]  # type: ignore [assignment]

    class Config:
        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "activity": "Training",
                "court_ids": ["641891ba48e5663d12ce4e8c"],
                "training_type": "Group",
                "training_type_info": {"end_datetime": 1704088800000},
                "creator_type": "clubs",
                "coach_id": "6400cecb508a676c944b672f",
                "created_by": "AQqnCFCtAYhlS7CyXHKlkN0UdbB2",
                "managed_by": "6431218c4eb075671ee34102",
                "min_level": 1,
                "max_level": 3,
                "require_player_level": False,
                "feedback_info": {
                    "get_feedback": False,
                    "average_feedback_rating": 0.0,
                    "number_of_feedback": 0,
                },
                "no_of_players": 4,
                "code": "ABC",
                "cancellation": {
                    "cancellation_period": 172800000,
                    "auto_cancel_time": 43200000,
                    "min_no_player": 3,
                },
                "payment": "PAY DIRECT",
                "payment_per_person": 400,
                "member_price": 20,
                "title": "Title for training.",
                "description": "This is a description for training.",
                "chat_id": "124",
                "group_id": "group_id_64259ec0811c4cb",
                "start_datetime": 1704067200000,
                "stop_datetime": 1704088800000,
                "hidden": False,
                "pictureUrl": "url",
                "recurrent": {
                    "status": True,
                    "rule": "",
                    "end_datetime": 1709272800000,
                    "repeat_every": 2,
                    "repeat_days": {
                        "sat": True,
                        "sun": False,
                        "mon": False,
                        "tue": False,
                        "wed": False,
                        "thu": False,
                        "fri": False,
                    },
                },
            }
        }


class UpdateBookTraining(BaseModel):
    """Update for training

    - activity: ACTIVITY_TYPE
    - court_ids: List[str]
    - training_type: Literal["Group", "Personal", "Course"]
    - training_type_info: Optional[TrainingTypeInfo]
    - creator_type: Optional[USER_TYPE]
    - coach_id: str
    - created_by: Optional[str]
    - managed_by: str
    - min_level: int
    - max_level: int
    - require_player_level: Optional[bool] = False
    - feedback_info: Optional[FeedbackInfo]
    - no_of_players: int
    - cancellation_time: int (x milliseconds until book time)
    - code: str
    - auto_cancel_time: int
    - auto_cancel_person: int
    - payment_per_person: int
    - title: str
    - description: str
    - chat_id: str
    - start_datetime: int
    - stop_datetime: int
    - recurrent: Recurrent

    """

    activity: Optional[ACTIVITY_TYPE]
    court_ids: Optional[List[ObjectIdStr]]
    training_type: Optional[TRAINING_TYPE]
    training_type_info: Optional[TrainingTypeInfo]
    creator_type: Optional[USER_TYPE]
    coach_id: Optional[ObjectIdStr]
    created_by: Optional[str]
    managed_by: Optional[str]
    min_level: Optional[float]
    max_level: Optional[float]
    require_player_level: Optional[bool] = False
    feedback_info: Optional[FeedbackInfo]
    no_of_players: Optional[int]
    code: Optional[str]
    cancellation: Optional[Cancellation]
    payment: Optional[PAYMENT_TYPE]
    individual_amount: Optional[Decimal]
    payment_per_person: Optional[float] = Field(..., deprecated=True)
    member_price: Optional[float]
    title: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = Field(None, max_length=1000)
    chat_id: Optional[str]
    group_id: Optional[str]
    start_datetime: Optional[int]
    stop_datetime: Optional[int]
    recurrent: Optional[Recurrent]
    hidden: Optional[bool]
    pictureUrl: Optional[str]
    banner_images_url: Optional[List[Optional[BannerImagesUrl]]]

    @root_validator
    def check_decimal_value(cls, values):
        try:
            if values.get("individual_amount") is None:
                values["individual_amount"] = Decimal128(
                    Decimal(str(values.get("payment_per_person", 0)))
                )

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(values.get("individual_amount", 0))

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_court_id_elements(cls, values):
        try:
            if not values.get("court_ids", []):
                raise ValueError("Cannot unselect all courts.")
            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("code") is not None:
                del values["code"]
            if (
                values.get("start_datetime") is None
                and values.get("stop_datetime") is None
            ):
                return values
            if (
                values.get("start_datetime") is None
                or values.get("stop_datetime") is None
            ):
                raise ValueError(
                    "Provide both start_datetime and end_datetime or neither."
                )

            if values.get("stop_datetime") - values.get("start_datetime") > 86400000:
                raise ValueError("Cannot book for more than 24 hours")

            # end datetime check
            if values.get("recurrent").status and (
                (
                    values.get("recurrent").end_datetime - values.get("start_datetime")
                )  # start time should be at least 30 minutes before end time
                < 1800000
                or (
                    values.get("stop_datetime") - values.get("start_datetime")
                )  # start time should be at least 30 minutes before stop time
                < 1800000
            ):
                raise ValueError("Bookings should be at least 30 minutes.")
            # At least 1 repeat day should be true
            if values.get("recurrent").status and not any(
                value
                for value in values.get("recurrent").dict()["repeat_days"].values()
            ):
                raise ValueError(
                    "You didn't choose any days for the recurring activity."
                )
        except Exception as e:
            raise_exception(e=e)
        return values

    @root_validator
    def player_number_validator(cls, values):
        try:
            if values["cancellation"] is None or values["no_of_players"] is None:
                return values
            if values["cancellation"].min_no_player > values["no_of_players"]:
                raise ValueError(
                    "The minimum players for auto-cancel can't be more than the total players"
                )
        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
                        "activity": "Training",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "training_type": "Group",
                        "creator_type": "clubs",
                        "coach_id": "640599daec69109fd3b5c03f",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 3,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "no_of_players": 4,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 3,
                        },
                        "payment": "PAY LATER",
                        "payment_per_person": 25,
                        "member_price": 20,
                        "title": "Title for training.",
                        "description": "Description for training.",
                        "chat_id": None,
                        "group_id": "group_id_64259ec0811c4cb",
                        "start_datetime": 1681156800000,  # 2023-04-11T02:00:00 GMT+6
                        "stop_datetime": 1681160400000,  # 2023-04-11T03:00:00 GMT+6
                        "recurrent": {"status": False},
                        "hidden": False,
                        "pictureUrl": "str",
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner2.jpg",
                                "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner3.jpg",
                                "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                            },
                        ],
                    },
                },
                "Recurrent": {
                    "value": {
                        "activity": "Training",
                        "court_ids": ["64259ec0811c4cb5dc27538f"],
                        "training_type": "Group",
                        "creator_type": "clubs",
                        "coach_id": "640599daec69109fd3b5c03f",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 3,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "no_of_players": 4,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 3,
                        },
                        "payment": "PAY DIRECT",
                        "payment_per_person": 25,
                        "member_price": 20,
                        "title": "Title for training.",
                        "description": "Description for training.",
                        "chat_id": None,
                        "group_id": "group_id_64259ec0811c4cb",
                        "start_datetime": 1681156800000,  # 2023-04-11T02:00:00 GMT+6
                        "stop_datetime": 1681160400000,  # 2023-04-11T03:00:00 GMT+6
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
                        "hidden": False,
                        "pictureUrl": "str",
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner2.jpg",
                                "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner3.jpg",
                                "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                            },
                        ],
                    },
                },
            }
        }


class BookTournament(BaseModel):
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
    - require_player_level: Optional[bool] = False
    - feedback_info: Optional[FeedbackInfo]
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
    - start_datetime: int
    - stop_datetime: int
    - recurrent: Recurrent
    - external_link: int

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
    require_player_level: Optional[bool] = False
    feedback_info: Optional[FeedbackInfo]
    no_of_players: int
    number_of_points: int
    number_of_rounds: Optional[int]
    code: Optional[str] = Field(max_length=12)
    qt_requests: Optional[int]
    private_code: Optional[str] = Field(None, max_length=12)
    cancellation: Cancellation
    payment: str
    individual_amount: Optional[Decimal]
    payment_per_person: float = Field(..., deprecated=True)
    member_price: Optional[float]
    private_tournament: bool
    group_id: Optional[str]
    description: Optional[str] = Field(None, max_length=1000)
    chat_id: Optional[str]
    qr_code: Optional[str]
    start_datetime: int
    stop_datetime: int
    recurrent: Recurrent
    external_link: Optional[str] = None
    pictureUrl: Optional[str]
    banner_images_url: Optional[List[Optional[BannerImagesUrl]]]

    @root_validator
    def check_decimal_value(cls, values):
        try:
            if values.get("individual_amount") is None:
                values["individual_amount"] = Decimal(
                    str(values.get("payment_per_person", 0))
                )

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(values.get("individual_amount", 0))

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_external_link(cls, values):
        try:
            if values.get("tournament_type") == "External":
                if values.get("external_link") is None:
                    raise ValueError("Please provide external link")
                else:
                    values["external_link"] = values.get("external_link")
            else:
                values["external_link"] = None

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_book_length(cls, values):
        try:
            if values.get("stop_datetime") - values.get("start_datetime") > 86400000:
                raise ValueError("Cannot book for more than 24 hours")

            # end datetime check
            if values.get("recurrent").status and (
                (
                    values.get("recurrent").end_datetime - values.get("start_datetime")
                )  # start time should be at least 30 minutes before end time
                < 1800000
                or (
                    values.get("stop_datetime") - values.get("start_datetime")
                )  # start time should be at least 30 minutes before stop time
                < 1800000
            ):
                raise ValueError("Bookings should be at least 30 minutes.")
            # At least 1 repeat day should be true
            if values.get("recurrent").status and not any(
                value
                for value in values.get("recurrent").dict()["repeat_days"].values()
            ):
                raise ValueError(
                    "You didn't choose any days for the recurring activity."
                )
        except Exception as e:
            raise_exception(e=e)
        return values

    @root_validator
    def player_number_validator(cls, values):
        try:
            if values.get("code", None) is not None and values.get("code", "") == "":
                values["code"] = None
            if values.get("code", None) is not None and (
                values.get("code")[-1] != "#"
                or not values.get("code")[:-1].isdigit()
                or len(values.get("code")) != 5
            ):
                raise ValueError(
                    "Only codes with 4 digits ending with a # is allowed. Example: 4321#"
                )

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

            if values["tournament_type"] in ["Americano", "Team Americano"]:
                assert (
                    values["no_of_players"] - 1 == values["number_of_rounds"]
                ), "For Americano/Team Americano, round number is total players/teams - 1."

        except Exception as e:
            raise_exception(e=e)
        return values

    @root_validator
    def remove_number_of_rounds_field_in_americano(cls, values):
        try:
            if (
                values.get("tournament_type")
                in ["Americano", "Team Americano", "Tournament"]
                and values["no_of_players"]
            ):
                values["number_of_rounds"] = values["no_of_players"] - 1
        except Exception as e:
            raise_exception(e=e)
        return values

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
                        "activity": "Tournament",
                        "court_ids": [
                            "64259ec0811c4cb5dc27538f",
                            "6436697488e254903dc834df",
                        ],
                        "tournament_type": "Mexicano",
                        "creator_type": "clubs",
                        "title": "Summer tournament",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 4,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "no_of_players": 24,
                        "number_of_points": 32,
                        "number_of_rounds": 8,
                        "code": "ABC",
                        "private_code": "APPLE",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 18,
                        },
                        "payment": "PAY DIRECT",
                        "payment_per_person": 120,
                        "member_price": 20,
                        "private_tournament": True,
                        "group_id": None,
                        "description": "This is a Non Recurrent Tournament.",
                        "chat_id": None,
                        "qr_code": None,
                        "start_datetime": 1681160400000,  # 2023-04-11T03:00:00 GMT+6
                        "stop_datetime": 1681164000000,  # 2023-04-11T04:00:00 GMT+6
                        "recurrent": {"status": False},
                        "pictureUrl": "url",
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner2.jpg",
                                "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner3.jpg",
                                "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                            },
                        ],
                    },
                },
                "Recurrent": {
                    "value": {
                        "activity": "Tournament",
                        "court_ids": [
                            "64259ec0811c4cb5dc27538f",
                            "6436697488e254903dc834df",
                        ],
                        "tournament_type": "Americano",
                        "creator_type": "clubs",
                        "title": "Summer tournament",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 4,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "no_of_players": 24,
                        "number_of_points": 32,
                        "member_price": 20,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 18,
                        },
                        "payment": "PAY LATER",
                        "payment_per_person": 120,
                        "private_tournament": False,
                        "group_id": "group_id_64259ec0811c4cb",
                        "description": "This is a Non Recurrent Tournament.",
                        "chat_id": "chat_id_64259ec0811c4cb5",
                        "qr_code": "https://www.google.com",
                        "start_datetime": 1681160400000,  # 2023-04-11T03:00:00 GMT+6
                        "stop_datetime": 1681164000000,  # 2023-04-11T04:00:00 GMT+6
                        "pictureUrl": "url",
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
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner2.jpg",
                                "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner3.jpg",
                                "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                            },
                        ],
                    },
                },
            }
        }


class GetBookTournament(BookTournament):
    id: str
    payment: Optional[str]  # type: ignore [assignment]

    class Config:
        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "activity": "Tournament",
                "court_ids": ["641891ba48e5663d12ce4e8c", "641892b97d57c9873af3e365"],
                "tournament_type": "Americano",
                "creator_type": "clubs",
                "title": "Summer tournament",
                "created_by": "ELUJh29dzXgvQPJvv1VFVaIVCCl2",
                "managed_by": "6431218c4eb075671ee34102",
                "min_level": 1,
                "max_level": 4,
                "require_player_level": False,
                "feedback_info": {
                    "get_feedback": False,
                    "average_feedback_rating": 0.0,
                    "number_of_feedback": 0,
                },
                "no_of_players": 24,
                "member_price": 20,
                "number_of_points": 32,
                "code": "ABC",
                "cancellation": {
                    "cancellation_period": 172800000,
                    "auto_cancel_time": 43200000,
                    "min_no_player": 22,
                },
                "payment": "PAY DIRECT",
                "payment_per_person": 120,
                "private_tournament": False,
                "group_id": "123",
                "description": "This is a Non Recurrent Tournament.",
                "chat_id": "123",
                "qr_code": "asd",
                "start_datetime": 1704067200000,
                "stop_datetime": 1704088800000,
                "recurrent": {
                    "status": True,
                    "rule": "",
                    "end_datetime": 1709272800000,
                    "repeat_every": 2,
                    "repeat_days": {
                        "sat": True,
                        "sun": False,
                        "mon": False,
                        "tue": False,
                        "wed": False,
                        "thu": False,
                        "fri": False,
                    },
                },
                "external_link": "https://www.padelmates.com",
            }
        }


class UpdateBookTournament(BaseModel):
    """Update for tournament

    - activity: ACTIVITY_TYPE
    - court_ids: List[str]
    - tournament_type: TOURNAMENT_TYPE
    - creator_type: Optional[USER_TYPE]
    - title: str
    - created_by: Optional[str]
    - managed_by: str
    - min_level: int
    - max_level: int
    - require_player_level: Optional[bool] = False
    - feedback_info: Optional[FeedbackInfo]
    - no_of_players: int
    - number_of_points: int
    - number_of_rounds: Optional[int]
    - code: str
    - cancellation: Cancellation
    - payment: str
    - payment_per_person: int
    - private_tournament: bool
    - group_id: str
    - description: str
    - chat_id: str
    - qr_code: str
    - start_datetime: int
    - stop_datetime: int
    - recurrent: Recurrent
    - external_link : Optional[str] = None

    """

    activity: Optional[ACTIVITY_TYPE]
    court_ids: Optional[List[ObjectIdStr]]
    tournament_type: Optional[TOURNAMENT_TYPE]
    creator_type: Optional[USER_TYPE]
    title: Optional[str] = Field(None, max_length=500)
    created_by: Optional[str]
    managed_by: Optional[str]
    min_level: Optional[float]
    max_level: Optional[float]
    require_player_level: Optional[bool] = False
    feedback_info: Optional[FeedbackInfo]
    no_of_players: Optional[int]
    number_of_points: Optional[int]
    number_of_rounds: Optional[int]
    code: Optional[str]
    private_code: Optional[str] = Field(None, max_length=12)
    cancellation: Optional[Cancellation]
    payment: Optional[str]
    individual_amount: Optional[float]
    payment_per_person: Optional[float] = Field(..., deprecated=True)
    member_price: Optional[float]
    private_tournament: Optional[bool]
    group_id: Optional[str]
    description: Optional[str] = Field(None, max_length=1000)
    chat_id: Optional[str]
    qr_code: Optional[str]
    start_datetime: Optional[int]
    stop_datetime: Optional[int]
    recurrent: Optional[Recurrent]
    external_link: Optional[str] = None
    pictureUrl: Optional[str]
    banner_images_url: Optional[List[Optional[BannerImagesUrl]]]

    @root_validator
    def check_decimal_value(cls, values):
        try:
            if values.get("individual_amount") is None:
                values["individual_amount"] = Decimal128(
                    Decimal(str(values.get("payment_per_person", 0)))
                )

            if values.get("payment_per_person") is None:
                values["payment_per_person"] = float(values.get("individual_amount", 0))

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_external_link(cls, values):
        try:
            if values.get("tournament_type") == "External":
                if values.get("external_link") is None:
                    raise ValueError("Please provide external link")
                else:
                    values["external_link"] = values.get("external_link")
            else:
                values["external_link"] = None

            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_court_id_elements(cls, values):
        try:
            if not values.get("court_ids", []):
                raise ValueError("Cannot unselect all courts.")
            return values
        except Exception as e:
            raise_exception(e=e)

    @root_validator
    def check_book_length(cls, values):
        if values.get("private_code") is not None:
            del values["private_code"]
        if values.get("code") is not None:
            del values["code"]
        try:
            if (
                values.get("start_datetime") is None
                and values.get("stop_datetime") is None
            ):
                return values
            if (
                values.get("start_datetime") is None
                or values.get("stop_datetime") is None
            ):
                raise ValueError(
                    "Provide both start_datetime and end_datetime or neither."
                )

            if values.get("stop_datetime") - values.get("start_datetime") > 86400000:
                raise ValueError("Cannot book for more than 24 hours")

            # end datetime check
            if values.get("recurrent").status and (
                (
                    values.get("recurrent").end_datetime - values.get("start_datetime")
                )  # start time should be at least 30 minutes before end time
                < 1800000
                or (
                    values.get("stop_datetime") - values.get("start_datetime")
                )  # start time should be at least 30 minutes before stop time
                < 1800000
            ):
                raise ValueError("Bookings should be at least 30 minutes.")
            # At least 1 repeat day should be true
            if values.get("recurrent").status and not any(
                value
                for value in values.get("recurrent").dict()["repeat_days"].values()
            ):
                raise ValueError(
                    "You didn't choose any days for the recurring activity."
                )
        except Exception as e:
            raise_exception(e=e)
        return values

    @root_validator
    def player_number_validator(cls, values):
        try:
            if values["cancellation"] is None:
                return values
            if values["no_of_players"] is None:
                raise ValueError("Provide the maximum number of players.")
            if values["cancellation"].min_no_player > values["no_of_players"]:
                raise ValueError(
                    "The minimum players for auto-cancel can't be more than the total players"
                )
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

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Non Recurrent": {
                    "value": {
                        "activity": "Tournament",
                        "court_ids": [
                            "64259ec0811c4cb5dc27538f",
                            "6436697488e254903dc834df",
                        ],
                        "tournament_type": "Americano",
                        "creator_type": "clubs",
                        "title": "Summer tournament",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 4,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "no_of_players": 24,
                        "member_price": 20,
                        "number_of_points": 32,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 18,
                        },
                        "payment": "PAY LATER",
                        "payment_per_person": 120,
                        "private_tournament": True,
                        "group_id": None,
                        "description": "This is a Non Recurrent Tournament.",
                        "chat_id": None,
                        "qr_code": None,
                        "start_datetime": 1681160400000,  # 2023-04-11T03:00:00 GMT+6
                        "stop_datetime": 1681164000000,  # 2023-04-11T04:00:00 GMT+6
                        "recurrent": {"status": False},
                        "pictureUrl": "url",
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner2.jpg",
                                "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner3.jpg",
                                "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                            },
                        ],
                    },
                },
                "Recurrent": {
                    "value": {
                        "activity": "Tournament",
                        "court_ids": [
                            "64259ec0811c4cb5dc27538f",
                            "6436697488e254903dc834df",
                        ],
                        "tournament_type": "Americano",
                        "creator_type": "clubs",
                        "title": "Summer tournament",
                        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                        "managed_by": "6431218c4eb075671ee34102",
                        "min_level": 1,
                        "max_level": 4,
                        "require_player_level": False,
                        "feedback_info": {
                            "get_feedback": False,
                            "average_feedback_rating": 0.0,
                            "number_of_feedback": 0,
                        },
                        "no_of_players": 24,
                        "number_of_points": 32,
                        "code": "ABC",
                        "cancellation": {
                            "cancellation_period": 172800000,
                            "auto_cancel_time": 43200000,
                            "min_no_player": 18,
                        },
                        "payment": "PAY DIRECT",
                        "payment_per_person": 120,
                        "member_price": 20,
                        "private_tournament": False,
                        "group_id": "group_id_64259ec0811c4cb",
                        "description": "This is a Non Recurrent Tournament.",
                        "chat_id": "chat_id_64259ec0811c4cb5",
                        "qr_code": "https://www.google.com",
                        "start_datetime": 1681160400000,  # 2023-04-11T03:00:00 GMT+6
                        "stop_datetime": 1681164000000,  # 2023-04-11T04:00:00 GMT+6
                        "pictureUrl": "url",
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
                        "banner_images_url": [
                            {
                                "bannerImg": "https://example.com/images/banner.jpg",
                                "bannerImgCropped": "https://example.com/images/banner_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner2.jpg",
                                "bannerImgCropped": "https://example.com/images/banner2_cropped.jpg",
                            },
                            {
                                "bannerImg": "https://example.com/images/banner3.jpg",
                                "bannerImgCropped": "https://example.com/images/banner3_cropped.jpg",
                            },
                        ],
                    },
                },
            }
        }


class PostFrontendDescription(BaseModel):
    activity_type: ACTIVITY_TYPE
    name: str = Field(max_length=100)
    description: str = Field(max_length=1000)

    class Config:
        """Coach model config"""

        schema_extra = {
            "example": {
                "activity_type": "Training",
                "name": "padel summer training",
                "description": "Get trained by the best padel player in town.",
            }
        }


class GetFrontendDescription(BaseModel):
    description: str

    class Config:
        """Coach model config"""

        schema_extra = {
            "example": {
                "description": "Get trained by the best padel player in town.",
            }
        }


class DescriptionMenu(BaseModel):
    id: str
    name: str
    activity_type: ACTIVITY_TYPE

    class Config:
        fields = {"id": {"alias": "_id"}}


class GetFrontendDescriptions(BaseModel):
    descriptions: List[Optional[DescriptionMenu]] = []

    class Config:
        schema_extra = {
            "example": {
                "descriptions": [
                    {
                        "_id": "6406dc32841a73983d331a44",
                        "name": "Training des 1",
                        "activity_type": "Training",
                    },
                    {
                        "_id": "6406dc32841a73983d331a45",
                        "name": "Training des 1",
                        "activity_type": "Tournament",
                    },
                ]
            }
        }


class ShareActivity(BaseModel):
    title: Optional[str]
    activity_record_id: str
    activity_id: Optional[str]
    activity_type: Optional[str]
    start_datetime: int
    end_datetime: int
    club_name: Optional[str]
    address: Optional[str]
    min_level: Optional[float]
    max_level: Optional[float]
    price_per_person: Optional[float]

    class Config:
        schema_extra = {
            "title": "Juan Americano",
            "activity_record_id": "6499a2f9108f6dfce8fc3da9",
            "activity_id": "6499a2f9d7ad5dafe4ff3f32",
            "activity_type": "tournament",
            "start_datetime": 1687960800000,
            "end_datetime": 1687968000000,
            "club_name": "Josef Demo Center",
            "address": "Södra sjögatan 5a",
            "min_level": 4,
            "max_level": 6,
            "price_per_person": 100,
        }


class ShareTournament(BaseModel):
    name: str
    address: str
    timestamp: int
    min_level: float
    max_level: float
    player_required: int
    link: str

    class Config:
        schema_extra = {
            "example": {
                "name": "Club Name",
                "address": "University Heights, Newark, New Jersey",
                "timestamp": 1704067200000,
                "min_level": 1,
                "max_level": 4,
                "player_required": 3,
                "link": "https://padelmates.se/app/#/app/1679899341939/added",
            }
        }


class GetBookedByPlayers(BaseModel):
    id: str
    player_id: str
    name: str
    photo_url: Optional[str]
    start_datetime: int
    stop_datetime: int
    court_ids: List[str]

    class Config:
        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "5f8f2f4f4c4a4a4a4a4a4a4a",
                "player_id": "643cbcc073db45dd9f0408d7",
                "name": "Rexie",
                "photo_url": "https://wakyma.com/blog/wp-content/uploads/2018/06/rexiecat.jpg",
                "start_datetime": 1681701452000,
                "stop_datetime": 1681701462000,
                "court_ids": ["64259ec0811c4cb5dc27538f"],
            }
        }


class PlayerInfo(BaseModel):
    player_id: str
    name: str
    photo_url: Optional[str]

    class Config:
        schema_extra = {
            "example": {
                "player_id": "643cbcc073db45dd9f0408d7",
                "name": "Rexie",
                "photo_url": "https://wakyma.com/blog/wp-content/uploads/2018/06/rexiecat.jpg",
            }
        }


class MatchPlayerInfo(BaseModel):
    player_id: str
    name: Optional[str]
    photo_url: Optional[str]
    paid: Optional[bool] = False

    class Config:
        schema_extra = {
            "example": {
                "player_id": "643cbcc073db45dd9f0408d7",
                "name": "Rexie",
                "photo_url": "https://wakyma.com/blog/wp-content/uploads/2018/06/rexiecat.jpg",
                "paid": "false",
            }
        }


class CourtInfo(BaseModel):
    court_id: str
    name: str


class TournamentSummary(BaseModel):
    player_info: List[PlayerInfo]
    matches: List[int]
    points_won: int
    points_lost: int
    total_points_played: int
    arrived: bool


class TournamentTeam(BaseModel):
    player_1: PlayerInfo
    player_2: PlayerInfo
    team_score: Optional[int]


class TournamentMatch(BaseModel):
    court_info: CourtInfo
    teams: Optional[List[TournamentTeam]]
    winner: Optional[str]


class TournamentRecord(BaseModel):
    tournament_type: TOURNAMENT_TYPE
    max_players: int
    no_participants: int
    no_rounds: int
    match_per_round: int
    court_ids: List[str]
    number_of_points: int
    summary: List[TournamentSummary]
    rounds: List[List[TournamentMatch]]


class ActivityHistory(BaseModel):
    club_id: str
    activity_id: str
    activity_record_id: str
    activity_type: ACTIVITY_TYPE
    record: TournamentRecord

    class Config:
        schema_extra = {
            "club_id": "WKLZBdorc2cu3VeoWHe7OmypP8b2",
            "activity_id": "645225a5e2fdcc9f35c4a78c",
            "activity_record_id": "6450c56fddcc30988d8aa9f3",
            "activity_type": "Tournament",
            "record": {
                "tournament_type": "Mexicano",
                "max_players": 8,
                "no_participants": 8,
                "no_rounds": 7,
                "match_per_round": 2,
                "court_ids": ["64259ec0811c4cb5dc27538f", "6436697488e254903dc834df"],
                "number_of_points": 32,
                "summary": [
                    {
                        "player_id": "A",
                        "matches": [],
                        "points_won": 0,
                        "points_lost": 0,
                        "total_points_played": 0,
                        "arrived": False,
                    },
                    {
                        "player_id": "B",
                        "matches": [],
                        "points_won": 0,
                        "points_lost": 0,
                        "total_points_played": 0,
                        "arrived": False,
                    },
                    {
                        "player_id": "C",
                        "matches": [],
                        "points_won": 0,
                        "points_lost": 0,
                        "total_points_played": 0,
                        "arrived": False,
                    },
                    {
                        "player_id": "D",
                        "matches": [],
                        "points_won": 0,
                        "points_lost": 0,
                        "total_points_played": 0,
                        "arrived": False,
                    },
                    {
                        "player_id": "E",
                        "matches": [],
                        "points_won": 0,
                        "points_lost": 0,
                        "total_points_played": 0,
                        "arrived": False,
                    },
                    {
                        "player_id": "F",
                        "matches": [],
                        "points_won": 0,
                        "points_lost": 0,
                        "total_points_played": 0,
                        "arrived": False,
                    },
                    {
                        "player_id": "G",
                        "matches": [],
                        "points_won": 0,
                        "points_lost": 0,
                        "total_points_played": 0,
                        "arrived": False,
                    },
                    {
                        "player_id": "H",
                        "matches": [],
                        "points_won": 0,
                        "points_lost": 0,
                        "total_points_played": 0,
                        "arrived": False,
                    },
                ],
                "rounds": [
                    [
                        {
                            "court_id": "64259ec0811c4cb5dc27538f",
                            "teams": [
                                {"player_1": "A", "player_2": "D", "team_score": 0},
                                {"player_1": "B", "player_2": "C", "team_score": 0},
                            ],
                            "winner": None,
                        },
                        {
                            "court_id": "6436697488e254903dc834df",
                            "teams": [
                                {"player_1": "E", "player_2": "H", "team_score": 0},
                                {"player_1": "F", "player_2": "G", "team_score": 0},
                            ],
                            "winner": None,
                        },
                    ]
                ],
            },
        }


class TournamentBracket(BaseModel):
    player_info: List[PlayerInfo]
    total_matches: int
    matches_won: int
    point_difference: int
    total_points: int


class TournamentParticipants(BaseModel):
    player_info: List[PlayerInfo]
    arrived: bool


class UpdateParticipantFlag(BaseModel):
    players: Union[str, List[str]]

    class Config:
        """Coach model config"""

        schema_extra: Dict[str, Any] = {
            "examples": {
                "Single": {
                    "value": {"players": "A"},
                },
                "Team": {
                    "value": {"players": ["A-1", "A-2"]},
                },
            }
        }


class RequestList(BaseModel):
    activity_joins_id: str
    player_infos: List[PlayerInfo]

    class Config:
        schema_extra = {
            "example": {
                "activity_joins_id": "645e63e2eeef4d3faa24bdf8",
                "player_ids": ["HPdj4KUbtgVs32UXyJSO1qyV21t2"],
            }
        }


class UserInfo(BaseModel):
    id: str
    name: str
    photo_url: Optional[str]
    email: Optional[str]
    phone_number: Optional[str]

    class Config:
        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "643cbcc073db45dd9f0408d7",
                "name": "Rexie",
                "photo_url": "https://wakyma.com/blog/wp-content/uploads/2018/06/rexiecat.jpg",
                "email": "rexie@gmail.com",
                "phone_number": "0703587908",
            }
        }


class GetActivityFilter(BaseModel):
    activity_record_id: Optional[str]
    activity_id: Optional[str]
    recurrent_id: Optional[str]
    activity_title: Optional[str]
    activity_type: Optional[str]
    sport_types: Optional[List[str]]
    category: Optional[str]
    start_datetime: Optional[int]
    end_datetime: Optional[int]
    court_ids: Optional[List[str]]
    created_by: Optional[str]
    managed_by: Optional[str]
    no_of_participants: Optional[int] = 0
    payment_per_person: Optional[float]
    coach_id: Optional[str]
    coach_name: Optional[str]
    coach_photo: Optional[str]
    total_capacity: Optional[int]
    courts: Optional[List[Dict[str, str]]]

    class Config:
        schema_extra = {
            "example": {
                "activity_record_id": "65ca18f9f514cd3c538b5bd8",
                "activity_id": "65ca18f9f514cd3c538b5bd4",
                "recurrent_id": "c5170b1d-192f-4e50-9cc9-b5c16782fdc3",
                "activity_title": "test coach",
                "activity_type": "Training",
                "sport_types": ["PADEL"],
                "category": "Group",
                "start_datetime": 1708592400000,
                "end_datetime": 1708594200000,
                "court_ids": ["6499850339d71bd6c38d1e08"],
                "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "managed_by": "KrbNsZyw67Q77uXLJDVfCmFdtEG2",
                "no_of_participants": 1,
                "payment_per_person": 5,
                "coach_id": "64d4aa29c68a4908db2d9978",
                "coach_name": "Coach 11",
                "coach_photo": "https://uploads.padelmates.co/images/bat.jpeg",
                "total_capacity": 4,
            }
        }


class GetFilteredActivites(BaseModel):
    total_upcoming_activities: int
    total_activities: int
    number_of_pages: int
    activities: List[GetActivityFilter]
