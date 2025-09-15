from typing import Optional

from pydantic import BaseModel, Field, validator

from CONSTANTS import ACTIVE_INACTIVE_STATUS


class DiscountSlot(BaseModel):
    """DiscountSlot model to add discount data"""

    status: bool
    slot_id: Optional[str]

    class Config:
        """DiscountSlot model config."""

        schema_extra = {"example": {"status": True, "slot_id": "d8f5ta8d7fx6ad9f67sd9"}}


class DiscountCodeValidity(BaseModel):
    """DiscountCodeValidity model to validate discount validity.

    - booking (bool): True if the discount is valid for booking
    - matches (bool): True if the discount is valid for matches
    - tournaments (bool): True if the discount is valid for tournaments
    - training (bool): True if the discount is valid for training

    """

    booking: Optional[DiscountSlot]
    matches: Optional[DiscountSlot]
    tournaments: Optional[DiscountSlot]
    training: Optional[DiscountSlot]

    class Config:
        """DiscountCodeValidity model config."""

        schema_extra = {
            "example": {
                "booking": {
                    "status": True,
                    "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                },
                "matches": {
                    "status": True,
                    "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                },
                "tournaments": {
                    "status": True,
                    "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                },
                "training": {
                    "status": True,
                    "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                },
            }
        }


class DiscountCode(BaseModel):
    """DiscountCode model to add discount data

    - name (str): Name of the discount
    - code (str): Code to be used by the user. Must contain both letters and numbers and no special characters
    - club_id (str): Id of the club
    - start_date (int): Start date of the discount in UTC milliseconds.
    - end_date (int): End date of the discount in UTC milliseconds.
    - status (ACTIVE_INACTIVE_STATUS): Status of the discount. ["Active", "Inactive"]
    - amount_in_percentage (float): Amount of discount in percentage
    - used (int): No. of times the discount code has been used
    - use_limit (int): No. of times the discount code can be used
    - valid_for (DiscountCodeValidity): Validity of the discount. {"booking": True, "matches": True, "tournaments": True, "training": True}

    """

    name: str = Field(..., min_length=3, max_length=100)
    code: str = Field(..., min_length=3, max_length=16)
    club_id: str
    start_date: int
    end_date: int
    status: ACTIVE_INACTIVE_STATUS
    amount_in_percentage: float = Field(gt=0, le=100)
    used: int = 0
    use_limit: Optional[int] = None
    valid_for: DiscountCodeValidity

    @validator("code")
    def validate_discount_code(cls, field_value):
        if (
            field_value.isalnum()
            and not field_value.isalpha()
            and not field_value.isdigit()
        ):
            return field_value
        else:
            raise ValueError(
                f"{field_value} must contain both letters and numbers and no special characters"
            )

    class Config:
        """DiscountCode model config"""

        schema_extra = {
            "example": {
                "name": "New year Discount",
                "code": "NYD23",
                "club_id": "k6Tg5h383WROLIKNmrLKuz3WS842",
                "start_date": 1686054403984,
                "end_date": 1687054403984,
                "status": "Active",
                "amount_in_percentage": 10,
                "used": 0,
                "use_limit": None,
                "valid_for": {
                    "booking": {
                        "status": True,
                        "slot_id": None,
                    },
                    "matches": {
                        "status": True,
                        "slot_id": None,
                    },
                    "tournaments": {
                        "status": True,
                        "slot_id": None,
                    },
                    "training": {
                        "status": True,
                        "slot_id": None,
                    },
                },
            }
        }


class GetDiscountCode(BaseModel):
    """GetDiscountCode model to get discount data"""

    id: str
    name: Optional[str]
    code: Optional[str]
    club_id: Optional[str]
    start_date: Optional[int]
    end_date: Optional[int]
    status: Optional[ACTIVE_INACTIVE_STATUS]
    amount_in_percentage: Optional[float]
    used: Optional[int] = 0
    use_limit: Optional[int] = None
    valid_for: Optional[DiscountCodeValidity]

    class Config:
        """GetDiscountCode model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "id": "647f2611d10413d402143da9",
                "name": "New year Discount",
                "code": "NYD23",
                "club_id": "k6Tg5h383WROLIKNmrLKuz3WS842",
                "start_date": 1686054403984,
                "end_date": 1687054403984,
                "status": "Active",
                "amount_in_percentage": 10,
                "used": 0,
                "use_limit": None,
                "valid_for": {
                    "booking": {
                        "status": True,
                        "slot_id": None,
                    },
                    "matches": {
                        "status": True,
                        "slot_id": None,
                    },
                    "tournaments": {
                        "status": True,
                        "slot_id": None,
                    },
                    "training": {
                        "status": True,
                        "slot_id": None,
                    },
                },
            }
        }


class UpdateDiscountCode(BaseModel):
    """UpdateDiscountCode model to update discount data

    - name Optional[str]: Name of the discount
    - code Optional[str]: Code to be used by the user. Must contain both letters and numbers and no special characters
    - start_date Optional[str]: Start date of the discount in UTC milliseconds.
    - end_date Optional[str]: End date of the discount in UTC milliseconds.
    - status: Status of the discount ["ACTIVE", "INACTIVE"]
    - amount_in_percentage (float): Amount of discount in percentage
    - used (int): No. of times the discount code has been used
    - use_limit (int): No. of times the discount code can be used
    - valid_for (str): Validity of the discount. {"booking": True, "matches": True, "tournaments": True, "training": True}

    """

    name: Optional[str] = Field(None, min_length=3, max_length=100)
    code: Optional[str] = Field(None, min_length=3, max_length=16)
    start_date: Optional[int]
    end_date: Optional[int]
    status: Optional[ACTIVE_INACTIVE_STATUS]
    amount_in_percentage: Optional[float] = Field(gt=0, le=100)
    use_limit: Optional[int]
    valid_for: Optional[DiscountCodeValidity]

    @validator("code")
    def validate_discount_code(cls, field_value):
        if (
            field_value.isalnum()
            and not field_value.isalpha()
            and not field_value.isdigit()
        ):
            return field_value
        else:
            raise ValueError(
                f"{field_value} must contain both letters and numbers and no special characters"
            )

    class Config:
        """UpdateDiscountCode model config"""

        schema_extra = {
            "example": {
                "name": "New year Discount",
                "code": "NYD23",
                "club_id": "k6Tg5h383WROLIKNmrLKuz3WS842",
                "start_date": 1686054403984,
                "end_date": 1687054403984,
                "status": "Active",
                "amount_in_percentage": 10,
                "use_limit": None,
                "valid_for": {
                    "booking": {
                        "status": True,
                        "slot_id": None,
                    },
                    "matches": {
                        "status": True,
                        "slot_id": None,
                    },
                    "tournaments": {
                        "status": True,
                        "slot_id": None,
                    },
                    "training": {
                        "status": True,
                        "slot_id": None,
                    },
                },
            }
        }


class CheckDiscountCode(BaseModel):
    """CheckDiscountCode model to check discount code"""

    name: Optional[str]
    code: Optional[str]
    status: Optional[bool] = False
    amount_in_percentage: float = Field(default=0, ge=0, le=100)
    max_discount_amount: Optional[int]

    class Config:
        """CheckDiscountCode model config"""

        schema_extra = {
            "example": {
                "name": "New year Discount",
                "code": "NYD23",
                "status": True,
                "amount_in_percentage": 10,
                "max_discount_amount": 100,
            }
        }
