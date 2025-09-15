from decimal import Decimal
from typing import List, Optional

from bson import ObjectId
from pydantic import BaseModel, Field, root_validator
from pydantic.json import ENCODERS_BY_TYPE

import utils
from schemas.generic import ObjectIdStr
from schemas.player_booking import SlotPrice

ENCODERS_BY_TYPE[ObjectId] = str


class Price(BaseModel):
    """Price model to add price data

    - club_id (str): id of the club that the price belongs to
    - price_list_id (str): id of the price list that the price belongs to
    - court_id (str): id of the court that the price belongs to
    - slot_id (str): id of the slot that the price belongs to
    - price (int): Price of the slot
    """

    club_id: str
    price_list_id: str
    court_id: str
    slot_id: str
    price: float = Field(..., ge=0)
    amount: Optional[Decimal] = Field(None, ge=0)

    class Config:
        """Price model config"""

        schema_extra = {
            "example": {
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "price_list_id": "d8f5ta8d7fx6ad9f67sd9",
                "court_id": "d8f5ta8d7fx6ad9f67sd9",
                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                "price": 1000.10,
                "amount": 1000.10,
            }
        }


class GetPrice(Price):
    """GetPrice model to get price data"""

    id: str

    class Config:
        """GetPrice model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "d8f5ta8d7fx6ad9f67sd9",
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "price_list_id": "d8f5ta8d7fx6ad9f67sd9",
                "court_id": "d8f5ta8d7fx6ad9f67sd9",
                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                "price": 1000.10,
                "amount": 1000.10,
            }
        }


class UpdatePrice(BaseModel):
    """UpdatePrice model to update price data"""

    price_list_id: Optional[str]
    court_id: Optional[str]
    slot_id: Optional[str]
    price: Optional[float] = Field(None, ge=0)
    amount: Optional[Decimal] = Field(None, ge=0)

    class Config:
        """UpdatePrice model config"""

        schema_extra = {
            "example": {
                "price_list_id": "d8f5ta8d7fx6ad9f67sd9",
                "court_id": "d8f5ta8d7fx6ad9f67sd9",
                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                "price": 1000,
            }
        }


class MultiplePrice(BaseModel):
    """MultiplePrice model to add multiple price data

    - court_id (str): id of the court that the price belongs to
    - slot_id (str): id of the slot that the price belongs to
    - price (int): Price of the slot
    """

    court_id: str
    slot_id: str
    price: float = Field(..., ge=0)
    amount: Optional[Decimal] = Field(None, ge=0)

    class Config:
        """MultiplePrice model config"""

        schema_extra = {
            "example": {
                "court_id": "d8f5ta8d7fx6ad9f67sd9",
                "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                "price": 1000.10,
                "amount": 1000.10,
            }
        }


class Prices(BaseModel):
    """Prices model to add multiple prices data

    - club_id (str): id of the club that the price belongs to
    - price_list_id (str): id of the price list that the price belongs to
    - prices (List[MultiplePrice]): List of prices
    """

    club_id: str
    price_list_id: str
    prices: List[MultiplePrice]

    class Config:
        """Prices model config"""

        schema_extra = {
            "example": {
                "club_id": "d8f5ta8d7fx6ad9f67sd9",
                "price_list_id": "d8f5ta8d7fx6ad9f67sd9",
                "prices": [
                    {
                        "court_id": "d8f5ta8d7fx6ad9f67sd9",
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                        "price": 1000.10,
                        "amount": 1000.10,
                    },
                    {
                        "court_id": "d8f5ta8d7fx6ad9f67sd9",
                        "slot_id": "d8f5ta8d7fx6ad9f67sd9",
                        "price": 1000.10,
                        "amount": 1000.10,
                    },
                ],
            }
        }


class SlotFrontend(BaseModel):
    """SlotFrontend model to add slot data
    according to frontend format

    - slot_id (str): id of the slot that the price belongs to
    - price (int): Price of the slot
    """

    slot_id: ObjectIdStr
    price: Optional[float] = Field(ge=0)
    amount: Optional[Decimal] = Field(ge=0)
    interval_prices: List[Optional[SlotPrice]] = Field(default_factory=list)

    @root_validator()
    def validate_price_and_amount(cls, values):
        """Add values to both price and amount if amount is not given"""
        try:
            if values.get("amount") is None and values.get("price") is None:
                raise ValueError("Price or Amount is required")

            if values.get("amount") is None:
                values["amount"] = Decimal(str(values.get("price", 0)))

            if values.get("price") is None:
                values["price"] = float(values.get("amount", 0))

            return values

        except Exception as e:
            utils.raise_exception(e=e)

    class Config:
        """SlotFrontend model config."""

        schema_extra = {
            "example": {
                "slot_id": "12323112312",
                "price": 10.10,
                "amount": 10.10,
                "interval_prices": [
                    {"duration": 60, "price": 1000},
                    {"duration": 90, "price": 1500},
                ],
            }
        }


class PriceFrontend(BaseModel):
    """PriceFrontend model to add multiple price data
    according to frontend format

    - court_id (str): id of the court that the price belongs to
    - slots (List[Slot]): List of Slot details according to frontend format
    """

    court_id: ObjectIdStr
    slots: List[SlotFrontend] = Field(..., min_items=1, max_items=15)

    # @validator("slots")
    # def validate_slot_number(cls, v):
    #     """Validate slot number - Slot number should be 1 to 3"""

    #     if len(v) < 1 or len(v) > 3:
    #         raise ValueError("Slot number should be 1 to 3")
    #     return v

    class Config:
        """PriceFrontend model config."""

        schema_extra = {
            "example": {
                "court_id": 1232131232,
                "slots": [
                    {
                        "slot_id": "12323112312",
                        "price": 10.10,
                        "amount": 10.10,
                        "interval_prices": [],
                    },
                    {
                        "slot_id": "12323112312",
                        "price": 10.10,
                        "amount": 10.10,
                        "interval_prices": [],
                    },
                    {
                        "slot_id": "12323112312",
                        "price": 10.10,
                        "amount": 10.10,
                        "interval_prices": [],
                    },
                ],
            }
        }


class MultiplePriceFrontend(BaseModel):
    """Schema to get initial multiple price from frontend"""

    club_id: str
    price_list_id: ObjectIdStr
    prices: List[PriceFrontend]

    class Config:
        """MultiplePriceFrontend model config"""

        schema_extra = {
            "example": {
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "price_list_id": "64259f88811c4cb5dc275390",
                "prices": [
                    {
                        "court_id": "64259ec0811c4cb5dc27538f",
                        "slots": [
                            {
                                "slot_id": "6417ffec242e5342173db012",
                                "price": 10.10,
                                "amount": 10.10,
                                "interval_prices": [
                                    {"duration": 60, "price": 1000},
                                    {"duration": 90, "price": 1500},
                                ],
                            },
                            {
                                "slot_id": "6418053217d8fcc7dc24cd04",
                                "price": 20.20,
                                "amount": 20.20,
                                "interval_prices": [
                                    {"duration": 60, "price": 1000},
                                    {"duration": 90, "price": 1500},
                                ],
                            },
                            {
                                "slot_id": "6425a052811c4cb5dc275391",
                                "price": 30.30,
                                "amount": 30.30,
                                "interval_prices": [
                                    {"duration": 60, "price": 1000},
                                    {"duration": 90, "price": 1500},
                                ],
                            },
                        ],
                    },
                    {
                        "court_id": "6436697488e254903dc834df",
                        "slots": [
                            {
                                "slot_id": "6417ffec242e5342173db012",
                                "price": 40.40,
                                "amount": 40.40,
                                "interval_prices": [
                                    {"duration": 60, "price": 1000},
                                    {"duration": 90, "price": 1500},
                                ],
                            },
                            {
                                "slot_id": "6418053217d8fcc7dc24cd04",
                                "price": 50.50,
                                "amount": 50.50,
                                "interval_prices": [
                                    {"duration": 60, "price": 1000},
                                    {"duration": 90, "price": 1500},
                                ],
                            },
                            {
                                "slot_id": "6425a052811c4cb5dc275391",
                                "price": 60.60,
                                "amount": 60.60,
                                "interval_prices": [
                                    {"duration": 60, "price": 1000},
                                    {"duration": 90, "price": 1500},
                                ],
                            },
                        ],
                    },
                ],
            }
        }


class GetSlotFrontend(BaseModel):
    slot_id: str
    price: Optional[float] = Field(ge=0)
    amount: Optional[Decimal] = Field(ge=0)
    interval_prices: List[Optional[SlotPrice]] = Field(default_factory=list)

    @root_validator()
    def validate_price_and_amount(cls, values):
        """Add values to both price and amount if amount is not given"""
        try:
            if values.get("amount") or values.get("price"):
                if values.get("amount") is None:
                    values["amount"] = Decimal(str(values.get("price", 0)))

                if values.get("price") is None:
                    values["price"] = float(values.get("amount", 0))

            return values

        except Exception as e:
            utils.raise_exception(e=e)

    class Config:
        schema_extra = {
            "example": {
                "slot_id": "12323112312",
                "price": 10.10,
                "amount": 10.10,
                "interval_prices": [
                    {"duration": 60, "price": 1000},
                    {"duration": 90, "price": 1500},
                ],
            }
        }


class GetPriceFrontend(BaseModel):
    court_id: str
    court_name: str
    slots: List[GetSlotFrontend]

    class Config:
        schema_extra = {
            "example": {
                "court_id": 1232131232,
                "slots": [
                    {
                        "slot_id": "12323112312",
                        "price": 10.10,
                        "amount": 10.10,
                        "interval_prices": [],
                    },
                    {
                        "slot_id": "12323112312",
                        "price": 10.10,
                        "amount": 10.10,
                        "interval_prices": [],
                    },
                    {
                        "slot_id": "12323112312",
                        "price": 10.10,
                        "amount": 10.10,
                        "interval_prices": [],
                    },
                ],
                "court_name": "Court Example",
            }
        }


class GetMultiplePriceFrontend(BaseModel):
    """Schema to get initial multiple price from frontend"""

    club_id: str
    price_list_id: str
    prices: List[GetPriceFrontend]

    class Config:
        """MultiplePriceFrontend model config"""

        schema_extra = {
            "example": {
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "price_list_id": "64259f88811c4cb5dc275390",
                "prices": [
                    {
                        "court_id": "64259ec0811c4cb5dc27538f",
                        "slots": [
                            {
                                "slot_id": "6417ffec242e5342173db012",
                                "price": 10.10,
                                "amount": 10.10,
                                "interval_prices": [],
                            },
                            {
                                "slot_id": "6418053217d8fcc7dc24cd04",
                                "price": 20.20,
                                "amount": 20.20,
                                "interval_prices": [],
                            },
                            {
                                "slot_id": "6425a052811c4cb5dc275391",
                                "price": 30.30,
                                "amount": 30.30,
                                "interval_prices": [],
                            },
                        ],
                        "court_name": "Court 1 Nahid",
                    },
                    {
                        "court_id": "6436697488e254903dc834df",
                        "slots": [
                            {
                                "slot_id": "6417ffec242e5342173db012",
                                "price": 40.40,
                                "amount": 40.40,
                                "interval_prices": [],
                            },
                            {
                                "slot_id": "6418053217d8fcc7dc24cd04",
                                "price": 50.50,
                                "amount": 50.50,
                                "interval_prices": [],
                            },
                            {
                                "slot_id": "6425a052811c4cb5dc275391",
                                "price": 60.60,
                                "amount": 60.60,
                                "interval_prices": [],
                            },
                        ],
                        "court_name": "Court 2",
                    },
                ],
            }
        }
