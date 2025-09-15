from typing import Any, List, Optional

from pydantic import BaseModel, Field

import utils
from CONSTANTS import CURRENCY


class Activity(BaseModel):
    activity_type: Optional[str]
    discount_percentage: Optional[int]
    status: Optional[bool]
    slot_id: Optional[str]


class Sport(BaseModel):
    member_future_booking_days: Optional[int]
    sport_type: Optional[str]
    activities: List[Optional[Activity]]


class Membership(BaseModel):
    id: str = Field(..., alias="_id")
    name: Optional[str]
    type: Optional[str]
    sub_type: Optional[str]
    price: Optional[int]
    club_id: Optional[str]
    created_by: Optional[str]
    managed_by: Optional[str]
    start_date: Optional[str]
    end_date: Optional[str]
    information: Optional[str]
    discount: Optional[int]
    discount_validity: Optional[Any]
    sports: List[Optional[Sport]]


class DiscountCode(BaseModel):
    id: str = Field(..., alias="_id")
    name: Optional[str]
    code: Optional[str]
    club_id: Optional[str]
    start_date: Optional[int]
    end_date: Optional[int]
    status: Optional[str]
    amount_in_percentage: Optional[int]
    used: Optional[int]
    valid_for: Optional[Any]
    use_limit: Optional[int]


class Member(BaseModel):
    name: Optional[str]
    email: Optional[str]
    punctuality: Optional[int]
    profilePic: Optional[str]
    count: Optional[int]
    isCoach: Optional[bool]
    pro: Optional[bool]
    role: Optional[str]


class Community(BaseModel):
    id: str = Field(..., alias="_id")
    name: Optional[str]
    description: Optional[str]
    center: Optional[Any]
    loc: Optional[Any]
    groupLocation: Optional[Any]
    groupType: Optional[str]
    backgroundImage: Optional[str]
    groupTopic: List[Optional[str]]
    gameType: Optional[str]
    members: List[Optional[Member]]
    invites: List[Any]
    requests: List[Any]
    categories: List[Any]
    posts: List[Any]
    __v: Optional[int]


class CreditPackage(BaseModel):
    id: str = Field(..., alias="_id")
    title: Optional[str]
    period: Optional[int]
    information: Optional[str]
    usp: List[Optional[str]]
    price: Optional[int]
    credit: Optional[int]
    club_id: Optional[str]
    removed: Optional[bool]


class Coach(BaseModel):
    id: Optional[str] = Field(..., alias="_id")
    name: Optional[str]
    club_id: Optional[str]
    info: Optional[str]
    photo_url: Optional[str]


class Player(BaseModel):
    id: Optional[str] = Field(..., alias="_id")
    follower_id: Optional[str]
    firebaseUID: Optional[str]
    name: Optional[str]
    email: Optional[str]
    profilePic: Optional[str]
    gender: Optional[str]
    onboarded: Optional[bool]
    isExistingUser: Optional[bool]
    isCoach: Optional[bool]
    pro: Optional[bool]
    ageRange: Optional[str]
    facebookLink: Optional[str]
    instagramLink: Optional[str]
    aboutMe: Optional[str]
    profilePicOld: Optional[str]
    profilePicThumb: Optional[str]
    removed: Optional[bool]
    hidden: Optional[bool]
    activated: Optional[bool]
    verified: Optional[bool]


class SearchResponse(BaseModel):
    memberships: List[Optional[Membership]] = Field(default_factory=list)
    discount_codes: List[Optional[DiscountCode]] = Field(default_factory=list)
    communities: List[Optional[Community]] = Field(default_factory=list)
    credit_packages: List[Optional[CreditPackage]] = Field(default_factory=list)
    coaches: List[Optional[Coach]] = Field(default_factory=list)
    players: List[Optional[Player]] = Field(default_factory=list)
