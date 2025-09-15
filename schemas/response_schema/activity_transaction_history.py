from datetime import datetime
from typing import List, Optional, Union

from pydantic import BaseModel


class Transaction(BaseModel):
    _id: Optional[str]
    paymentType: Optional[str]
    sourceType: Optional[str]
    sourceId: Optional[str]
    currency: Optional[str]
    amount: Optional[float]
    description: Optional[str]
    userType: Optional[str]
    userId: Optional[str]
    discount: Optional[float]
    discountedAmount: Optional[float]
    status: Optional[str]
    receiptUrl: Optional[str]
    clubId: Optional[str]
    activityId: Optional[str]
    gameType: Optional[str]
    createdAt: Optional[datetime]
    credit_history: Optional[List]
    creditUsed: Optional[int]
    paymentMethod: Optional[str]


class Player(BaseModel):
    _id: Optional[str]
    name: Optional[str]
    email: Optional[str]
    mongodb_id: Optional[str]
    photo_url: Optional[str]
    phone_number: Optional[str]
    payment: Optional[str]
    transaction: Optional[Transaction]


class ActivityJoin(BaseModel):
    _id: Optional[str]
    club_id: Optional[str]
    player_ids: List[Optional[str]]
    team: Optional[bool]
    game_lead: Optional[str]
    position: Optional[str]
    payment_method: Optional[str]
    payment_status: Optional[str]
    amount: Optional[float]
    join_request: Optional[str]
    waiting: Optional[bool]
    invited: Optional[bool]
    fully_paid: Optional[bool]
    createdAt: Optional[datetime]
    players: List[Optional[Player]]
    payment_info: Optional[List]
    description: Optional[str]


class ActivityTransactionHistory(BaseModel):
    _id: Optional[str]
    club_id: Optional[str]
    activity_id: Optional[str]
    activity_type: Optional[str]
    title: Optional[str]
    description: Optional[str]
    total_price: Optional[float]
    total_paid_amount: Optional[float]
    no_of_players: Optional[int]
    court_ids: List[Optional[str]]
    start_datetime: int
    end_datetime: int
    expire_at: Optional[datetime]
    players: List[Optional[Union[List, str]]]
    createdAt: Optional[datetime]
    activity_joins: List[Optional[ActivityJoin]]
