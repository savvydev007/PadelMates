from typing import Dict, List, Optional

from pydantic import BaseModel, Field, validator


class CreditPackage(BaseModel):
    club_id: str
    title: str
    period: int
    information: str
    usp: List[str]
    price: float
    credit: float
    allow_usage_in_child_clubs: Optional[bool] = Field(default=True)

    @validator("credit")
    def validate_credits(cls, v):
        """Validate credits"""
        return round(v, 2)

    class Config:
        """CreditPackage model config"""

        schema_extra = {
            "example": {
                "club_id": "39myrc9348mrxt3794",
                "title": "Package Title",
                "period": 1,
                "information": "Some package information",
                "usp": ["USP 1", "USP 2"],
                "price": 99,
                "credit": 200,
                "allow_usage_in_child_clubs": True,
            }
        }


class GetCreditPackage(BaseModel):
    credit_package_id: str
    club_id: str
    title: str
    period: int = Field(description="Period in months")
    information: str
    usp: List[str]
    price: float
    credit: float
    allow_usage_in_child_clubs: Optional[bool] = Field(default=True)
    club_info: Optional[Dict]

    class Config:
        """CreditPackage model config"""

        schema_extra = {
            "example": {
                "credit_package_id": "655b69fc3c67bc715d55302a",
                "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
                "title": "Package Title",
                "period": 1,
                "information": "Some package information",
                "usp": ["USP 1", "USP 2"],
                "price": 99,
                "credit": 200,
                "allow_usage_in_child_clubs": True,
            }
        }


class CreateCreditPackage(BaseModel):
    title: str
    period: int
    information: str
    usp: List[str]
    price: float
    credit: float
    allow_usage_in_child_clubs: Optional[bool] = Field(default=True)

    @validator("credit")
    def validate_credits(cls, v):
        """Validate credits"""
        if v:
            return round(v, 2)
        return None

    class Config:
        """CreateCreditPackage model config"""

        schema_extra = {
            "example": {
                "title": "Package Title",
                "period": 1,
                "information": "Some package information",
                "usp": ["USP 1", "USP 2"],
                "price": 99,
                "credit": 200,
                "allow_usage_in_child_clubs": True,
            }
        }


class UpdateCreditPackage(BaseModel):
    title: Optional[str]
    period: Optional[int]
    information: Optional[str]
    usp: Optional[List[str]]
    price: Optional[float]
    credit: Optional[float]
    allow_usage_in_child_clubs: Optional[bool] = Field(default=True)

    @validator("credit")
    def validate_credits(cls, v):
        """Validate credits"""
        if v:
            return round(v, 2)
        return None

    class Config:
        """UpdateCreditPackage model config"""

        schema_extra = {
            "example": {
                "title": "Package Title",
                "period": 1,
                "information": "Some package information",
                "usp": ["USP 1", "USP 2"],
                "price": 99,
                "credit": 200,
                "allow_usage_in_child_clubs": True,
            }
        }
