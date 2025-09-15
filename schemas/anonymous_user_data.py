from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from utils.util import get_current_datetime_in_utc


class AnonymousUser(BaseModel):
    latitude: float
    longitude: float
    favorite_locations: List[Dict]
    level_assessment: float
    gender: Optional[str]
    ageRange: Optional[str]
    total_club_activities: int
    total_upcoming_club_activities: int
    total_player_activities: int
    total_player_tournaments: int
    user_id: str
    createdAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    updatedAt: Optional[datetime] = Field(default_factory=get_current_datetime_in_utc)
    v: Optional[int] = Field(default=1, const=True, alias="__v")
