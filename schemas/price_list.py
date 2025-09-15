from typing import Dict, Optional

from bson import ObjectId
from pydantic import BaseModel, Field, root_validator
from pydantic.json import ENCODERS_BY_TYPE

import utils
from schemas.generic import ObjectIdStr

ENCODERS_BY_TYPE[ObjectId] = str


class PriceList(BaseModel):
    """PriceList model to add price list data

    - name (str): Name of the price list
    - club_id (str): ID of the club
    - active (bool): Active price list
    - default (bool): Default price list
    - start_date (int): Start date of the price list
    - end_date (int): End date of the price list
    - slot_ids (dict): Slot IDs of the price list
    """

    name: str = Field(..., min_length=3, max_length=100)
    club_id: str
    active: Optional[bool] = True
    default: Optional[bool] = False
    start_date: int = Field(..., example=1620000000)
    end_date: int = Field(..., example=1620000000)
    slot_ids: dict = Field(
        ...,
        example={
            "id_1": "60d4f1a9e0f9c8f0d4a4c4c4",
            "id_2": "60d4f1a9e0f9c8f0d4a4c4c4",
        },
    )

    # a validator that checks if end_date is greater than start_date
    @root_validator
    def check_end_date(cls, values):
        if values.get("end_date") <= values.get("start_date"):
            utils.raise_exception(
                message="End date must be greater than start date!",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        return values

    class Config:
        """PriceList model config"""

        schema_extra = {
            "example": {
                "name": "Price List 2",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "active": True,
                "start_date": 1682899200000,
                "end_date": 1685577600000,
                "slot_ids": {
                    "id_1": "6417ffec242e5342173db012",
                    "id_2": "6418053217d8fcc7dc24cd04",
                    "id_3": "6425a052811c4cb5dc275391",
                },
            }
        }


class GetPriceList(PriceList):
    """GetPriceList model to get price list data"""

    id: str
    price_warning: Optional[bool] = False

    class Config:
        """GetPriceList model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "60d4f1a9e0f9c8f0d4a4c4c4",
                "name": "Price List 1",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "active": True,
                "default": False,
                "start_date": 1682899200000,
                "end_date": 1685577600000,
                "slot_ids": {
                    "id_1": "6417ffec242e5342173db012",
                    "id_2": "6418053217d8fcc7dc24cd04",
                    "id_3": "6425a052811c4cb5dc275391",
                },
                "price_warning": True,
            }
        }


class UpdatePriceList(BaseModel):
    """UpdatePriceList model to update price list data"""

    name: Optional[str] = Field(None, min_length=3, max_length=100)
    active: Optional[bool] = Field(None, example=True)
    start_date: Optional[int] = Field(None, example=1620000000)
    end_date: Optional[int] = Field(None, example=1620000000)
    slot_ids: Optional[Dict[str, ObjectIdStr]] = Field(
        None,
        example={
            "id_1": "60d4f1a9e0f9c8f0d4a4c4c4",
            "id_2": "60d4f1a9e0f9c8f0d4a4c4c4",
        },
    )

    # a validator that checks if start_date is present, end_date should also be present or vice-versa
    @root_validator
    def check_dates(cls, values):
        start_date = values.get("start_date")
        end_date = values.get("end_date")
        if start_date and not end_date:
            utils.raise_exception(
                message="to update start_date, end_date is also required",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        if end_date and not start_date:
            utils.raise_exception(
                message="to update end_date, start_date is also required",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        return values

    # a validator that checks if end_date is greater than start_date
    @root_validator
    def check_end_date(cls, values):
        if (
            values.get("end_date")
            and values.get("start_date")
            and values.get("end_date") <= values.get("start_date")
        ):
            utils.raise_exception(
                message="end_date must be greater than start_date",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        return values

    class Config:
        """UpdatePriceList model config"""

        schema_extra = {
            "example": {
                "name": "Price List 1",
                "active": True,
                "start_date": 1683072000000,
                "end_date": 1685577600000,
                "slot_ids": {
                    "id_1": "6417ffec242e5342173db012",
                    "id_2": "6418053217d8fcc7dc24cd04",
                    "id_3": "6425a052811c4cb5dc275391",
                },
            }
        }
