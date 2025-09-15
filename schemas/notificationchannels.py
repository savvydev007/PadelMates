from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from CONSTANTS import NOTIFICATION_MATCH_TYPE, NOTIFICATION_TYPE, PROFILE_TYPE, SECTION
from utils import get_current_datetime_in_utc


class NotificationPayload(BaseModel):
    id: Optional[str]  # activity_record_id of related activity
    type: NOTIFICATION_TYPE
    matchType: Optional[NOTIFICATION_MATCH_TYPE]  # if type tournament
    email: str  # sender email
    profileType: Optional[PROFILE_TYPE]
    club_id: Optional[str]
    section: Optional[SECTION]

    # activityName: Optional[str]
    # clubName: Optional[str]
    # date: Optional[str]
    # requested: Optional[str]
    # requestEmail: Optional[str]

    # route : “match / tournament / profile / group / community / booking / chat”,
    # userId : “userId”,
    # action : “join activity”,


class NotificationChannel(BaseModel):
    userId: Optional[str]  # Receiver user id
    email: EmailStr  # Receiver email
    imageUrl: Optional[str] = ""  # Sender image url
    title: Optional[str] = ""
    body: Optional[str] = ""

    payload: Optional[NotificationPayload]

    createdAt: datetime = Field(default_factory=get_current_datetime_in_utc)
    updatedAt: datetime = Field(default_factory=get_current_datetime_in_utc)
    v: Optional[int] = 0

    class Config:
        fields = {"v": {"alias": "__v"}}


class NotificationPayloadSeriesGame(BaseModel):
    type: Optional[str]
    clubId: Optional[str]
    clubName: Optional[str]
    clubTimeZone: Optional[str]
    country: Optional[str]
    amount: Optional[str]
    currency: Optional[str]
    cancellationFee: Optional[str]
    leagueId: Optional[str]
    leagueName: Optional[str]
    divisionId: Optional[str]
    divisionName: Optional[str]
    seasonId: Optional[str]
    matchId: Optional[str]
    payFor: Optional[str]
    gameType: Optional[str]
    timestampStartDatetimeUTC: Optional[str]
    timestampEndDatetimeUTC: Optional[str]
    matchType: Optional[str]
    imageUrl: Optional[str]


class NotificationChannelSeriesGame(BaseModel):
    userId: Optional[str]  # Receiver user id
    email: Optional[EmailStr]  # Receiver email
    imageUrl: Optional[str] = ""  # Sender image url
    title: Optional[str] = ""
    body: Optional[str] = ""

    payload: Optional[NotificationPayloadSeriesGame]

    createdAt: datetime = Field(default_factory=get_current_datetime_in_utc)
    updatedAt: datetime = Field(default_factory=get_current_datetime_in_utc)
    v: Optional[int] = 0

    class Config:
        fields = {"v": {"alias": "__v"}}
