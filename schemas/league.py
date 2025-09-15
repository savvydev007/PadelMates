from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, validator

import utils
from CONSTANTS import (
    DIVISION_TYPE,
    LEAGUE_TYPE,
    LEAGUE_USER_TYPE,
    MATCH_TYPE,
    PAYMENT_STATUS_TYPE,
    POINT_MODE,
    SEASON_STATUS,
    WEEKDAY,
)
from schemas.generic import ObjectIdStr


class LevelRange(BaseModel):
    minLevel: int
    maxLevel: int


class DivisionTeam(BaseModel):
    teamId: str
    teamName: Optional[str] = Field(default="")
    status: Optional[PAYMENT_STATUS_TYPE] = Field(default="UNPAID")
    paid: Optional[bool]
    paymentTransactionId: Optional[str]
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())


class WeekDaySlots(BaseModel):
    startTime: str
    endTime: str

    @validator("startTime", "endTime")
    def validate_time_format(cls, field_value):
        try:
            dt = datetime.strptime(field_value, "%H:%M")
            hour_str = f"{dt.hour:02d}"
            minute_str = f"{dt.minute:02d}"
            return f"{hour_str}:{minute_str}"

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%H:%M'") from e


class BookedCourtsTimes(BaseModel):
    """Division Book Court Times model"""

    courtId: ObjectIdStr
    weekday: List[WEEKDAY]
    weekdaySlots: List[WeekDaySlots]


class DivisionPointTable(BaseModel):
    teamId: str = Field(default="")
    teamName: str = Field(default="")
    winMatches: int = Field(default=0)
    playedMatches: int = Field(default=0)
    totalMatches: int = Field(default=0)
    setDifference: int = Field(default=0)
    gameDifference: int = Field(default=0)
    points: float = Field(default=0.0)
    currentPosition: int = Field(default=0)
    positionChange: int = Field(default=0)


class Division(BaseModel):
    """Season Division model"""

    name: Optional[str] = Field(min_length=3, max_length=100)
    level: int
    subLevel: Optional[str]
    seasonId: str
    leagueId: str
    pricePerTeam: Optional[int] = Field(default=0)
    bookedCourtsTimes: List[Optional[BookedCourtsTimes]] = Field(default_factory=list)
    levelRange: Optional[LevelRange]
    matchLength: Optional[int]
    teams: List[Optional[DivisionTeam]] = Field(default_factory=list)
    pointsTable: List[Optional[DivisionPointTable]] = Field(default_factory=list)
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    updatedAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    removed: Optional[bool] = Field(default=False)
    draft: Optional[bool] = Field(default=False)


class DraftDivision(BaseModel):
    """Draft season division model"""

    name: Optional[str] = Field(min_length=3, max_length=100)
    level: Optional[int]
    subLevel: Optional[str]
    seasonId: Optional[str]
    leagueId: Optional[str]
    matchLength: Optional[int]
    pricePerTeam: Optional[int]
    bookedCourtsTimes: Optional[List[Optional[BookedCourtsTimes]]] = Field(
        default_factory=list
    )
    levelRange: Optional[LevelRange]
    teams: Optional[List[Optional[DivisionTeam]]] = Field(default_factory=list)
    pointsTable: Optional[List[Optional[DivisionPointTable]]] = Field(
        default_factory=list
    )
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    updatedAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    leagueType: Optional[LEAGUE_TYPE] = Field(default="NORMAL")
    removed: Optional[bool] = Field(default=False)
    draft: Optional[bool] = Field(default=False)


class SeasonSettings(BaseModel):
    """Season Settings model of a league"""

    matchReminder: int
    unscheduledTime: Optional[int]
    extraBookingScheduledRemovalTime: Optional[int] = Field(default=0)
    numberOfSets: Optional[int]
    pointsPerSetWon: Optional[float]
    gameLeadInLastSetToWin: Optional[int]
    winnerPointsByWalkOver: Optional[int]
    pointsPerSetDraw: Optional[float] = Field(default=0.0)
    winPointsForMatch: Optional[float]
    drawPointsForMatch: Optional[float]
    pointMode: POINT_MODE = Field(default="PER_SET")


class DraftSeasonSettings(BaseModel):
    """Season setting model for draft League"""

    matchReminder: Optional[int]
    unscheduledTime: Optional[int]
    extraBookingScheduledRemovalTime: Optional[int] = Field(default=0)
    numberOfSets: Optional[int]
    pointsPerSetWon: Optional[float]
    gameLeadInLastSetToWin: Optional[int]
    winnerPointsByWalkOver: Optional[int]
    pointsPerSetDraw: Optional[float] = Field(default=0.0)
    winPointsForMatch: Optional[float]
    drawPointsForMatch: Optional[float]
    pointMode: POINT_MODE = Field(default="PER_SET")


class LeagueSeason(BaseModel):
    """League Season model of a Season"""

    leagueId: Optional[str]
    startDate: str
    endDate: str
    registrationStartDate: str
    registrationEndDate: str
    matchType: MATCH_TYPE
    sportType: Optional[str]
    settings: SeasonSettings
    divisionType: DIVISION_TYPE
    teamsPerDivision: int
    numberOfDivisions: Optional[int]
    matchesPerTeamPerWeek: Optional[int]
    promotionTeamsCount: Optional[int] = Field(default=0)
    relegationTeamsCount: Optional[int] = Field(default=0)
    bookedExtraCourtsTimes: List[Optional[BookedCourtsTimes]] = Field(
        default_factory=list
    )
    removed: Optional[bool] = Field(default=False)
    draft: Optional[bool] = Field(default=False)
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    updatedAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())

    @validator("startDate", "endDate", "registrationStartDate", "registrationEndDate")
    def validate_time_format(cls, field_value):
        try:
            dt = datetime.strptime(field_value, "%Y-%m-%d")
            year_str = f"{dt.year:04d}"
            month_str = f"{dt.month:02d}"
            day_str = f"{dt.day:02d}"
            return f"{year_str}-{month_str}-{day_str}"

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%Y-%m-%d'") from e


class DraftLeagueSeason(BaseModel):
    """Draft League Season model of a Season"""

    leagueId: Optional[str]
    startDate: Optional[str]
    endDate: Optional[str]
    registrationStartDate: Optional[str]
    registrationEndDate: Optional[str]
    matchType: Optional[MATCH_TYPE]
    sportType: Optional[str]
    settings: Optional[DraftSeasonSettings]
    divisionType: Optional[DIVISION_TYPE]
    teamsPerDivision: Optional[int]
    numberOfDivisions: Optional[int]
    matchesPerTeamPerWeek: Optional[int]
    promotionTeamsCount: Optional[int]
    relegationTeamsCount: Optional[int]
    bookedExtraCourtsTimes: Optional[List[Optional[BookedCourtsTimes]]] = Field(
        default_factory=list
    )
    removed: Optional[bool] = Field(default=False)
    draft: Optional[bool] = Field(default=False)
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    updatedAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())


class League(BaseModel):
    """League info model to validate the league data."""

    name: Optional[str] = Field(min_length=3, max_length=100)
    clubId: str
    profilePic: Optional[str]
    informationText: Optional[str]
    rulesText: Optional[str]
    removed: Optional[bool] = Field(default=False)
    draft: Optional[bool] = Field(default=False)
    leagueType: Optional[LEAGUE_TYPE] = Field(default="NORMAL")
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    updatedAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())


class DraftLeague(BaseModel):
    """League info model to validate the Draft league data."""

    name: Optional[str] = Field(min_length=3, max_length=100)
    clubId: Optional[str]
    profilePic: Optional[str]
    informationText: Optional[str]
    rulesText: Optional[str]
    removed: Optional[bool] = Field(default=False)
    draft: Optional[bool] = Field(default=False)
    leagueType: Optional[LEAGUE_TYPE] = Field(default="NORMAL")
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    updatedAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())


class TeamPlayer(BaseModel):
    playerId: str
    profilePic: Optional[str]
    profilePicThumb: Optional[str]
    name: Optional[str]
    personalNumber: Optional[str]
    email: Optional[str]
    phoneNumber: Optional[str]
    isAdmin: Optional[bool] = Field(default=False)


class Team(BaseModel):
    """Season Division model"""

    name: Optional[str] = Field(min_length=3, max_length=100)
    adminId: Optional[str]
    players: List[Optional[TeamPlayer]] = Field(default_factory=list)
    leagueId: Optional[str]
    preferredDivisionLevel: Optional[int]
    preferToBePlacedAtDifferentDivision: Optional[bool]
    removed: Optional[bool] = Field(default=False)
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    updatedAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())


class CreateLeagueDivision(BaseModel):
    name: Optional[str] = Field(min_length=3, max_length=100)
    level: int
    subLevel: Optional[str]
    bookedCourtsTimes: List[Optional[BookedCourtsTimes]] = Field(default_factory=list)
    levelRange: Optional[LevelRange]
    pricePerTeam: Optional[int] = Field(default=0)
    matchLength: Optional[int]


class CreateDraftLeagueDivision(BaseModel):
    name: Optional[str] = Field(min_length=3, max_length=100)
    level: Optional[int]
    subLevel: Optional[str]
    bookedCourtsTimes: Optional[List[Optional[BookedCourtsTimes]]] = Field(
        default_factory=list
    )
    levelRange: Optional[LevelRange]
    pricePerTeam: Optional[int] = Field(default=0)
    matchLength: Optional[int]


class BaseCrudLeague(BaseModel):
    """Create League info model to validate the league data."""

    name: Optional[str] = Field(min_length=3, max_length=100)
    clubId: Optional[str]
    informationText: Optional[str]
    rulesText: Optional[str]
    profilePic: Optional[str]
    leagueType: Optional[LEAGUE_TYPE] = Field(default="NORMAL")


class CreateLeague(BaseCrudLeague):
    leagueId: Optional[str]
    settings: SeasonSettings
    matchType: MATCH_TYPE
    sportType: Optional[str]
    divisionType: DIVISION_TYPE
    teamsPerDivision: int
    numberOfDivisions: Optional[int]
    matchesPerTeamPerWeek: Optional[int] = Field(default=1)
    promotionTeamsCount: Optional[int]
    relegationTeamsCount: Optional[int]
    firstSeasonStartDate: str
    firstSeasonEndDate: Optional[str]
    firstSeasonRegistrationStartDate: str
    firstSeasonRegistrationEndDate: str
    bookedExtraCourtsTimes: List[Optional[BookedCourtsTimes]] = Field(
        default_factory=list
    )
    divisions: List[Optional[CreateLeagueDivision]] = Field(default_factory=list)

    @validator(
        "firstSeasonStartDate",
        "firstSeasonEndDate",
        "firstSeasonRegistrationStartDate",
        "firstSeasonRegistrationEndDate",
    )
    def validate_time_format(cls, field_value):
        try:
            if field_value:
                dt = datetime.strptime(field_value, "%Y-%m-%d")
                year_str = f"{dt.year:04d}"
                month_str = f"{dt.month:02d}"
                day_str = f"{dt.day:02d}"
                return f"{year_str}-{month_str}-{day_str}"
            else:
                return field_value

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%Y-%m-%d'") from e

    class Config:
        """League info model config."""

        schema_extra = {
            "example": {
                "name": "League name",
                "clubId": "39myrc9348mrxt3794",
                "informationText": "league information",
                "rulesText": "league rules",
                "profilePic": "url",
                "settings": {
                    "matchReminder": 24,
                    "unscheduledTime": 24,
                    "extraBookingScheduledRemovalTime": 24,
                    "numberOfSets": 3,
                    "pointsPerSetWon": 2,
                    "gameLeadInLastSetToWin": 2,
                    "winnerPointsByWalkOver": 3,
                    "pointsPerSetDraw": 1.0,
                    "winPointsForMatch": 2,
                    "drawPointsForMatch": 2,
                    "pointMode": "PER_SET",
                },
                "matchType": "Single",
                "sportType": "string",
                "divisionType": "Straight",
                "teamsPerDivision": 8,
                "numberOfDivisions": 4,
                "matchesPerTeamPerWeek": 1,
                "promotionTeamsCount": 4,
                "relegationTeamsCount": 4,
                "firstSeasonStartDate": "2023-06-20",
                "firstSeasonEndDate": "2023-07-25",
                "firstSeasonRegistrationStartDate": "2023-03-20",
                "firstSeasonRegistrationEndDate": "2023-04-28",
                "bookedExtraCourtsTimes": [
                    {
                        "courtId": "39myrc9348mrxt3794",
                        "weekday": ["Sat", "Sun"],
                        "weekdaySlots": [{"startTime": "14:00", "endTime": "16:00"}],
                    }
                ],
                "divisions": [
                    {
                        "name": "division Name",
                        "level": 1,
                        "subLevel": "Beginner",
                        "pricePerTeam": 100,
                        "matchLength": 60,
                        "bookedCourtsTimes": [
                            {
                                "courtId": "39myrc9348mrxt3794",
                                "weekday": ["Sat", "Sun"],
                                "weekdaySlots": [
                                    {"startTime": "14:00", "endTime": "16:00"}
                                ],
                            }
                        ],
                        "levelRange": {"minLevel": 1, "maxLevel": 2},
                    }
                ],
            }
        }


class CreateDraftLeague(BaseCrudLeague):
    leagueId: Optional[str]
    settings: Optional[DraftSeasonSettings]
    matchType: Optional[MATCH_TYPE]
    sportType: Optional[str]
    divisionType: Optional[DIVISION_TYPE]
    teamsPerDivision: Optional[int]
    numberOfDivisions: Optional[int]
    matchesPerTeamPerWeek: Optional[int]
    promotionTeamsCount: Optional[int]
    relegationTeamsCount: Optional[int]
    firstSeasonStartDate: Optional[str]
    firstSeasonEndDate: Optional[str]
    firstSeasonRegistrationStartDate: Optional[str]
    firstSeasonRegistrationEndDate: Optional[str]
    bookedExtraCourtsTimes: Optional[List[Optional[BookedCourtsTimes]]] = Field(
        default_factory=list
    )
    divisions: Optional[List[Optional[CreateDraftLeagueDivision]]] = Field(
        default_factory=list
    )
    leagueType: Optional[LEAGUE_TYPE] = Field(default="NORMAL")

    @validator(
        "firstSeasonStartDate",
        "firstSeasonEndDate",
        "firstSeasonRegistrationStartDate",
        "firstSeasonRegistrationEndDate",
    )
    def validate_time_format(cls, field_value):
        try:
            if field_value:
                dt = datetime.strptime(field_value, "%Y-%m-%d")
                year_str = f"{dt.year:04d}"
                month_str = f"{dt.month:02d}"
                day_str = f"{dt.day:02d}"
                return f"{year_str}-{month_str}-{day_str}"
            else:
                return None
        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%Y-%m-%d'") from e

    class Config:
        """Draft League info model config."""

        schema_extra = {
            "example": {
                "name": "League name",
                "clubId": "39myrc9348mrxt3794",
                "informationText": "league information",
                "rulesText": "league rules",
                "profilePic": "url",
                "settings": {
                    "matchReminder": 24,
                    "unscheduledTime": 24,
                    "extraBookingScheduledRemovalTime": 24,
                    "numberOfSets": 3,
                    "pointsPerSetWon": 2,
                    "gameLeadInLastSetToWin": 2,
                    "winnerPointsByWalkOver": 3,
                    "pointsPerSetDraw": 1.0,
                    "winPointsForMatch": 2,
                    "drawPointsForMatch": 2,
                    "pointMode": "PER_SET",
                },
                "matchType": "Single",
                "sportType": "string",
                "divisionType": "Straight",
                "teamsPerDivision": 8,
                "numberOfDivisions": 4,
                "matchesPerTeamPerWeek": 1,
                "promotionTeamsCount": 4,
                "relegationTeamsCount": 4,
                "firstSeasonStartDate": "2023-06-20",
                "firstSeasonEndDate": "2023-07-25",
                "firstSeasonRegistrationStartDate": "2023-03-20",
                "firstSeasonRegistrationEndDate": "2023-04-28",
                "bookedExtraCourtsTimes": [
                    {
                        "courtId": "39myrc9348mrxt3794",
                        "weekday": ["Sat", "Sun"],
                        "weekdaySlots": [{"startTime": "14:00", "endTime": "16:00"}],
                    }
                ],
                "divisions": [
                    {
                        "name": "division Name",
                        "level": 1,
                        "subLevel": "Beginner",
                        "pricePerTeam": 100,
                        "matchLength": 60,
                        "bookedCourtsTimes": [
                            {
                                "courtId": "39myrc9348mrxt3794",
                                "weekday": ["Sat", "Sun"],
                                "weekdaySlots": [
                                    {"startTime": "14:00", "endTime": "16:00"}
                                ],
                            }
                        ],
                        "levelRange": {"minLevel": 1, "maxLevel": 2},
                    }
                ],
            }
        }


class UpdateSeasonSettings(BaseModel):
    """Season Settings model of a update league"""

    matchReminder: Optional[int]
    unscheduledTime: Optional[int]
    extraBookingScheduledRemovalTime: Optional[int]
    numberOfSets: Optional[int]
    pointsPerSetWon: Optional[float]
    gameLeadInLastSetToWin: Optional[int]
    winnerPointsByWalkOver: Optional[int]
    pointsPerSetDraw: Optional[float] = Field(default=0.0)
    winPointsForMatch: Optional[float]
    drawPointsForMatch: Optional[float]
    pointMode: POINT_MODE = Field(default="PER_SET")


class UpdateLeagueSeason(BaseModel):
    """League Season model of a Season"""

    leagueId: Optional[str]
    startDate: Optional[str]
    endDate: Optional[str]
    registrationStartDate: Optional[str]
    registrationEndDate: Optional[str]
    matchType: Optional[MATCH_TYPE]
    sportType: Optional[str]
    settings: Optional[UpdateSeasonSettings]
    divisionType: Optional[DIVISION_TYPE]
    teamsPerDivision: Optional[int]
    numberOfDivisions: Optional[int]
    matchesPerTeamPerWeek: Optional[int]
    promotionTeamsCount: Optional[int]
    relegationTeamsCount: Optional[int]
    bookedExtraCourtsTimes: Optional[List[Optional[BookedCourtsTimes]]]

    @validator("startDate", "endDate", "registrationStartDate", "registrationEndDate")
    def validate_time_format(cls, field_value):
        try:
            if field_value:
                dt = datetime.strptime(field_value, "%Y-%m-%d")
                year_str = f"{dt.year:04d}"
                month_str = f"{dt.month:02d}"
                day_str = f"{dt.day:02d}"
                return f"{year_str}-{month_str}-{day_str}"
            return None

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%Y-%m-%d'") from e


class UpdateLeague(BaseCrudLeague):
    settings: Optional[UpdateSeasonSettings]
    matchType: Optional[MATCH_TYPE]
    sportType: Optional[str]
    divisionType: Optional[DIVISION_TYPE]
    teamsPerDivision: Optional[int]
    numberOfDivisions: Optional[int]
    matchesPerTeamPerWeek: Optional[int]
    promotionTeamsCount: Optional[int]
    relegationTeamsCount: Optional[int]
    firstSeasonStartDate: Optional[str]
    firstSeasonEndDate: Optional[str]
    firstSeasonRegistrationStartDate: Optional[str]
    firstSeasonRegistrationEndDate: Optional[str]
    bookedExtraCourtsTimes: List[Optional[BookedCourtsTimes]] = Field(
        default_factory=list
    )
    divisions: Optional[List[Optional[CreateLeagueDivision]]]

    @validator(
        "firstSeasonStartDate",
        "firstSeasonEndDate",
        "firstSeasonRegistrationStartDate",
        "firstSeasonRegistrationEndDate",
    )
    def validate_time_format(cls, field_value):
        try:
            if field_value:
                dt = datetime.strptime(field_value, "%Y-%m-%d")
                year_str = f"{dt.year:04d}"
                month_str = f"{dt.month:02d}"
                day_str = f"{dt.day:02d}"
                return f"{year_str}-{month_str}-{day_str}"
            return None

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%Y-%m-%d'") from e

    class Config:
        """League info model config."""

        schema_extra = {
            "example": {
                "name": "League name",
                "clubId": "39myrc9348mrxt3794",
                "informationText": "league information",
                "rulesText": "league rules",
                "profilePic": "url",
                "settings": {
                    "matchReminder": 24,
                    "unscheduledTime": 24,
                    "extraBookingScheduledRemovalTime": 24,
                    "numberOfSets": 3,
                    "pointsPerSetWon": 2,
                    "gameLeadInLastSetToWin": 2,
                    "winnerPointsByWalkOver": 3,
                    "pointsPerSetDraw": 1,
                    "winPointsForMatch": 2,
                    "drawPointsForMatch": 2,
                    "pointMode": "PER_SET",
                },
                "matchType": "Single",
                "sportType": "string",
                "divisionType": "Straight",
                "teamsPerDivision": 8,
                "numberOfDivisions": 4,
                "matchesPerTeamPerWeek": 1,
                "promotionTeamsCount": 4,
                "relegationTeamsCount": 4,
                "firstSeasonStartDate": "2023-06-20",
                "firstSeasonEndDate": "2023-07-25",
                "firstSeasonRegistrationStartDate": "2023-03-20",
                "firstSeasonRegistrationEndDate": "2023-04-28",
                "bookedExtraCourtsTimes": [
                    {
                        "courtId": "39myrc9348mrxt3794",
                        "weekday": ["Sat", "Sun"],
                        "weekdaySlots": [{"startTime": "14:00", "endTime": "16:00"}],
                    }
                ],
                "divisions": [
                    {
                        "name": "division Name",
                        "level": 1,
                        "subLevel": "Beginner",
                        "pricePerTeam": 100,
                        "matchLength": 60,
                        "bookedCourtsTimes": [
                            {
                                "courtId": "39myrc9348mrxt3794",
                                "weekday": ["Sat", "Sun"],
                                "weekdaySlots": [
                                    {"startTime": "14:00", "endTime": "16:00"}
                                ],
                            }
                        ],
                        "levelRange": {"minLevel": 1, "maxLevel": 2},
                    }
                ],
            }
        }


class GetSeason(DraftLeagueSeason):
    """League Season model of a league Season"""

    id: str = Field(..., alias="_id")
    allMatchesPlayed: bool = Field(default=False)


class GetLeagueDivision(DraftDivision):
    id: str = Field(..., alias="_id")
    seasonId: str


class GetLeague(BaseCrudLeague):
    id: str = Field(..., alias="_id")
    status: Optional[SEASON_STATUS]
    timezone: Optional[str]
    latestSeasonId: Optional[str]
    divisions: List[Optional[GetLeagueDivision]]
    seasons: List[Optional[GetSeason]]
    draft: Optional[bool]

    class Config:
        """League info model config."""

        schema_extra = {
            "example": {
                "_ id": "XYmyrc9348mrxt3794",
                "name": "League name",
                "clubId": "39myrc9348mrxt3794",
                "profilePic": "url",
                "status": "Upcoming",
                "latestSeasonId": "XYmyrc9348mrxt3794",
                "draft": False,
                "informationText": "league information",
                "rulesText": "league rules",
                "timezone": "Europe/Stockholm",
                "seasons": [
                    {
                        "_id": "65368db96c16aad7a85fd378",
                        "startDate": "2023-06-20",
                        "endDate": "2023-06-27",
                        "registrationStartDate": "2023-03-20",
                        "registrationEndDate": "2023-04-20",
                        "matchType": "Double",
                        "sportType": "string",
                        "settings": {
                            "matchReminder": 24,
                            "unscheduledTime": 24,
                            "extraBookingScheduledRemovalTime": 24,
                            "numberOfSets": 3,
                            "pointsPerSetWon": 2,
                            "gameLeadInLastSetToWin": 2,
                            "winnerPointsByWalkOver": 5,
                        },
                        "divisionType": "Straight",
                        "teamsPerDivision": 8,
                        "numberOfDivisions": 4,
                        "pricePerTeam": 100,
                        "matchesPerTeamPerWeek": 1,
                        "promotionTeamsCount": 4,
                        "relegationTeamsCount": 4,
                        "bookedExtraCourtsTimes": [
                            {
                                "courtId": "39myrc9348mrxt3794",
                                "weekday": ["Sat", "Sun"],
                                "weekdaySlots": [
                                    {"startTime": "14:00", "endTime": "16:00"}
                                ],
                            }
                        ],
                        "createdAt": "2023-06-24T17:21:49.945+00:00",
                        "updatedAt": "2023-06-24T17:21:49.945+00:00",
                        "allMatchesPlayed": False,
                    }
                ],
                "divisions": [
                    {
                        "_id": "65368db96c16aad7a85fd378",
                        "name": "division Name",
                        "level": 1,
                        "subLevel": "Beginner",
                        "pricePerTeam": 100,
                        "matchLength": 60,
                        "bookedCourtsTimes": [
                            {
                                "courtId": "39myrc9348mrxt3794",
                                "weekday": ["Sat", "Sun"],
                                "weekdaySlots": [
                                    {"startTime": "14:00", "endTime": "16:00"}
                                ],
                            }
                        ],
                        "levelRange": {"minLevel": 1, "maxLevel": 2},
                    }
                ],
            }
        }


class GetLeagueListPeriod(BaseModel):
    startDate: str
    endDate: str


class GetLeagueListDivisions(BaseModel):
    id: str = Field(..., alias="_id")
    seasonId: str
    name: Optional[str]
    level: Optional[int]
    subLevel: Optional[str]
    matchLength: Optional[int]


class GetLeagueList(BaseModel):
    id: str = Field(..., alias="_id")
    name: Optional[str]
    period: Optional[GetLeagueListPeriod]
    registrationStartDate: Optional[str]
    registrationEndDate: Optional[str]
    status: Optional[SEASON_STATUS]
    latestSeasonId: Optional[str]
    leagueType: Optional[LEAGUE_TYPE] = Field(default="NORMAL")
    roundScheduleGenerated: Optional[bool] = Field(default=False)
    divisions: List[Optional[GetLeagueListDivisions]] = Field(default=[])
    draft: Optional[bool]
    deletable: Optional[bool] = Field(default=False)

    class Config:
        """Get League list model config."""

        schema_extra = {
            "example": [
                {
                    "_id": "<leagueId>",
                    "name": "string",
                    "period": {"startDate": "2023-01-20", "endDate": "2023-01-25"},
                    "status": "Upcoming",
                    "latestSeasonId": "65368db96c16aad7a85fd378",
                    "draft": False,
                    "deletable": False,
                    "divisions": [
                        {
                            "_id": "65368db96c16aad7a85fd378",
                            "seasonId": "65368db96c16aad7a85fd378",
                            "level": "number",
                            "subLevel": "string",
                            "name": "string",
                            "matchLength": 60,
                        },
                    ],
                }
            ]
        }


class RoundScheduleTeamPlayer(BaseModel):
    playerId: str
    name: Optional[str]
    profilePic: Optional[str]
    profilePicThumb: Optional[str]
    isAdmin: Optional[bool] = Field(default=False)


class RoundScheduleTeam(BaseModel):
    teamId: str
    teamName: Optional[str]
    players: List[Optional[RoundScheduleTeamPlayer]] = Field(default_factory=list)


class MatchScore(BaseModel):
    teamId: str
    score: int


class MatchSets(BaseModel):
    setNumber: int
    scores: List[Optional[MatchScore]] = Field(default_factory=list)


class BaseSeriesMatch(BaseModel):
    bookingId: Optional[str]
    startDatetime: Optional[int]
    endDatetime: Optional[int]
    courtId: Optional[str]
    courtName: Optional[str]
    equipmentProviderTeam: Optional[str]
    teams: List[Optional[RoundScheduleTeam]] = Field(default_factory=list)
    sets: List[Optional[MatchSets]] = Field(default_factory=list)


class SeriesMatch(BaseSeriesMatch):
    divisionId: ObjectIdStr
    scheduleRound: int
    unscheduledByType: Optional[LEAGUE_USER_TYPE]
    unscheduledById: Optional[str]
    walkoverById: Optional[str]
    createdAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    updatedAt: Optional[datetime] = Field(default=utils.get_current_datetime_in_utc())
    removed: Optional[bool] = Field(default=False)
    notify: Optional[bool] = Field(default=False)


class GetSeriesMatch(BaseSeriesMatch):
    id: str = Field(alias="_id")
    divisionId: str
    scheduleRound: int
    unscheduledByType: Optional[LEAGUE_USER_TYPE]
    unscheduledById: Optional[str]
    walkoverById: Optional[str]
    code: Optional[str]
    playerAbleToReScheduleMatch: bool = Field(default=True)
    playerAbleToUnscheduleMatch: bool = Field(default=True)


class GetDivision(BaseModel):
    """Get Division model"""

    id: str = Field(..., alias="_id")
    name: Optional[str]
    level: int
    subLevel: Optional[str]
    seasonId: str
    leagueId: str
    pricePerTeam: Optional[int]
    matchLength: Optional[int]
    bookedCourtsTimes: List[Optional[BookedCourtsTimes]] = Field(default=[])
    levelRange: Optional[LevelRange]
    teams: List[Optional[DivisionTeam]] = Field(default=[])
    pointsTable: List[Optional[DivisionPointTable]] = Field(default=[])
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]
    roundsSchedule: List[Optional[List[Optional[GetSeriesMatch]]]]
    showPayButton: bool = Field(default=False)
    seasonAllMatchesPlayed: bool = Field(default=False)

    class Config:
        """Division info model config."""

        schema_extra = {
            "example": {
                "_id": "myrc9348mrxt3794",
                "name": "division Name",
                "level": 1,
                "subLevel": "Beginner",
                "seasonId": "39myrc9348mrxt3794",
                "leagueId": "abmyrc9348mrxt379t",
                "pricePerTeam": 100,
                "matchLength": 60,
                "showPayButton": False,
                "seasonAllMatchesPlayed": False,
                "bookedCourtsTimes": [
                    {
                        "courtId": "39myrc9348mrxt3794",
                        "weekday": ["Sat", "Sun"],
                        "weekdaySlots": [{"startTime": "14:00", "endTime": "16:00"}],
                    }
                ],
                "levelRange": {"minLevel": 1, "maxLevel": 2},
                "teams": [
                    {
                        "teamId": "39myrc9348mrxt3794",
                        "paid": True,
                        "status": "PAID",
                        "paymentTransactionId": "zysdfqed",
                    }
                ],
                "createdAt": "2023-06-24T17:21:49.945+00:00",
                "updatedAt": "2023-06-24T17:21:49.945+00:00",
                "roundsSchedule": [
                    [
                        {
                            "bookingId": "39myrc9348mrxt3794",
                            "startDatetime": "1687693181991",
                            "endDatetime": "1687693181991",
                            "courtId": "39myrc9348mrxt3794",
                            "code": "ABC",
                            "courtName": "court name",
                            "equipmentProviderTeam": "39myrc9348mrxt3794",
                            "scheduleRound": 1,
                            "unscheduledByType": "CLUB",
                            "unscheduledById": "39myrc9348mrxt3794",
                            "walkoverById": "39myrc9348mrxt3794",
                            "teams": [
                                {
                                    "teamId": "39myrc9348mrxt3794",
                                    "teamName": "team A",
                                    "players": [
                                        {
                                            "playerId": "yxmyrc9348mrxt3794",
                                            "profilePic": "url",
                                            "name": "Player name",
                                            "isAdmin": True,
                                        }
                                    ],
                                }
                            ],
                            "sets": [
                                {
                                    "setNumber": 1,
                                    "scores": [
                                        {"teamId": "txmyrc9348mrxt3794", "score": 6},
                                        {"teamId": "oxmyrc9348mrxt3794", "score": 5},
                                    ],
                                }
                            ],
                        }
                    ]
                ],
            }
        }


class UpdateDivision(BaseModel):
    """Update Division model"""

    name: Optional[str] = Field(min_length=3, max_length=100)
    level: Optional[int]
    subLevel: Optional[str]
    seasonId: Optional[ObjectIdStr]
    bookedCourtsTimes: Optional[List[Optional[BookedCourtsTimes]]]
    levelRange: Optional[LevelRange]
    teams: Optional[List[DivisionTeam]]
    matchLength: Optional[int]
    pricePerTeam: Optional[int]

    class Config:
        """Division info model config."""

        schema_extra = {
            "example": {
                "name": "division Name",
                "level": 1,
                "subLevel": "a",
                "seasonId": "39myrc9348mrxt3794",
                "pricePerTeam": 100,
                "bookedCourtsTimes": [
                    {
                        "courtId": "39myrc9348mrxt3794",
                        "weekday": ["Sat", "Sun"],
                        "weekdaySlots": [{"startTime": "14:00", "endTime": "16:00"}],
                    }
                ],
                "levelRange": {"minLevel": 1, "maxLevel": 2},
                "teams": [
                    {
                        "teamId": "39myrc9348mrxt3794",
                        "paid": True,
                        "status": "PAID",
                        "paymentTransactionId": "zysdfqed",
                    }
                ],
            }
        }


class UpdateTeamPaidStatusInDivision(BaseModel):
    """
    Pydantic model representing the request body for updating the paid status of a team in a division.

    Attributes:
        status (str): Indicates the paid status of the team (True for paid, False for unpaid).

    Config:
        schema_extra (dict): Provides an example JSON object for the model.
    """

    status: PAYMENT_STATUS_TYPE

    class Config:
        schema_extra = {"example": {"status": "PAID"}}


class GetTeamListTeamPlayer(BaseModel):
    playerId: str
    profilePic: Optional[str]
    name: Optional[str]
    isAdmin: Optional[bool]


class GetTeamList(BaseModel):
    """Get list  of team"""

    id: str = Field(..., alias="_id")
    name: str
    players: List[Optional[TeamPlayer]]
    createdAt: Optional[datetime]
    isAdded: Optional[bool] = Field(default=False)

    class Config:
        """Team info model config."""

        schema_extra = {
            "example": {
                "name": "Team A",
                "adminId": "Uyxsrc9348mrxt3794",
                "players": [
                    {
                        "playerId": "ytxsrc9348mrxt3794",
                        "profilePic": "url",
                        "name": "Player name",
                        "isAdmin": False,
                    }
                ],
                "createdAt": "2023-10-20T10:31:59.789000",
            }
        }


class AddDeleteTeamDivision(BaseModel):
    teamId: ObjectIdStr

    class Config:
        """add team to division"""

        schema_extra = {"example": {"teamId": "652fa089fe87573cd8cc3286"}}


class RegisteredUnregisteredTeam(BaseModel):
    id: str = Field(..., alias="_id")
    # name: Optional[str] = Field(min_length=3, max_length=100)
    name: Optional[str]
    adminId: Optional[str]
    players: List[Optional[TeamPlayer]]
    leagueId: Optional[str]
    preferredDivisionLevel: Optional[int]
    preferToBePlacedAtDifferentDivision: Optional[bool]
    createdAt: Optional[datetime]


class GetRegisteredUnregisteredTeamInfo(BaseModel):
    new: List[RegisteredUnregisteredTeam]
    old: List[RegisteredUnregisteredTeam]

    class Config:
        schema_extra = {
            "example": {
                "new": [
                    {
                        "_id": "655320a6cf09c7d43d25d751",
                        "name": "string2",
                        "adminId": "6526d7fd4f13d7f8e1e64c39",
                        "players": [
                            {
                                "playerId": "652918664c0f2f3389dea686",
                                "profilePic": "",
                                "profilePicThumb": "",
                                "name": "M Tanvir Ahmed Rasel",
                                "email": "tanvir@padelmates.se",
                                "phoneNumber": "12122",
                                "isAdmin": True,
                            }
                        ],
                        "leagueId": "65529c7ff5f3ce4640270389",
                        "preferredDivisionLevel": 1,
                        "preferToBePlacedAtDifferentDivision": True,
                        "createdAt": "2023-12-09T00:52:06.561+00:00",
                    }
                ],
                "old": [
                    {
                        "_id": "655320a6cf09c7d43d25d751",
                        "name": "string2",
                        "adminId": "6526d7fd4f13d7f8e1e64c39",
                        "players": [
                            {
                                "playerId": "652918664c0f2f3389dea686",
                                "profilePic": "",
                                "profilePicThumb": "",
                                "name": "M Tanvir Ahmed Rasel",
                                "email": "tanvir@padelmates.se",
                                "phoneNumber": "12122",
                                "isAdmin": True,
                            }
                        ],
                        "leagueId": "65529c7ff5f3ce4640270389",
                        "preferredDivisionLevel": 1,
                        "preferToBePlacedAtDifferentDivision": True,
                        "createdAt": "2023-12-09T00:52:06.561+00:00",
                    }
                ],
            }
        }


class CreateSeason(BaseModel):
    """Create Season model of a Season"""

    leagueId: Optional[ObjectIdStr]
    startDate: str
    endDate: str
    registrationStartDate: str
    registrationEndDate: str
    matchType: MATCH_TYPE
    sportType: Optional[str]
    settings: SeasonSettings
    divisionType: DIVISION_TYPE
    teamsPerDivision: int
    numberOfDivisions: Optional[int]
    matchesPerTeamPerWeek: Optional[int]
    promotionTeamsCount: Optional[int] = Field(default=0)
    relegationTeamsCount: Optional[int] = Field(default=0)
    bookedExtraCourtsTimes: List[Optional[BookedCourtsTimes]] = Field(
        default_factory=list
    )

    @validator("startDate", "endDate", "registrationStartDate", "registrationEndDate")
    def validate_time_format(cls, field_value):
        try:
            dt = datetime.strptime(field_value, "%Y-%m-%d")
            year_str = f"{dt.year:04d}"
            month_str = f"{dt.month:02d}"
            day_str = f"{dt.day:02d}"
            return f"{year_str}-{month_str}-{day_str}"

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%Y-%m-%d'") from e


class NewSeason(LeagueSeason):
    previousSeasonId: Optional[ObjectIdStr]
    divisions: List[Optional[CreateLeagueDivision]] = Field(default_factory=list)

    class Config:
        """League info model config."""

        schema_extra = {
            "example": {
                "previousSeasonId": "65529c7ff5f3ce464027038a",
                "startDate": "2023-06-20",
                "endDate": "2023-06-27",
                "registrationStartDate": "2023-03-20",
                "registrationEndDate": "2023-04-20",
                "matchType": "Double",
                "sportType": "string",
                "settings": {
                    "matchReminder": 24,
                    "unscheduledTime": 24,
                    "extraBookingScheduledRemovalTime": 24,
                    "numberOfSets": 3,
                    "pointsPerSetWon": 2,
                    "gameLeadInLastSetToWin": 2,
                    "winnerPointsByWalkOver": 5,
                },
                "divisionType": "Straight",
                "teamsPerDivision": 8,
                "numberOfDivisions": 4,
                "pricePerTeam": 100,
                "matchesPerTeamPerWeek": 1,
                "promotionTeamsCount": 4,
                "relegationTeamsCount": 4,
                "bookedExtraCourtsTimes": [
                    {
                        "courtId": "39myrc9348mrxt3794",
                        "weekday": ["Sat", "Sun"],
                        "weekdaySlots": [{"startTime": "14:00", "endTime": "16:00"}],
                    }
                ],
                "divisions": [
                    {
                        "name": "division Name",
                        "level": 1,
                        "subLevel": "a",
                        "pricePerTeam": 100,
                        "matchLength": 60,
                        "bookedCourtsTimes": [
                            {
                                "courtId": "39myrc9348mrxt3794",
                                "weekday": ["Sat", "Sun"],
                                "weekdaySlots": [
                                    {"startTime": "14:00", "endTime": "16:00"}
                                ],
                            }
                        ],
                        "levelRange": {"minLevel": 1, "maxLevel": 2},
                    }
                ],
            }
        }


class UpdateLeagueDivision(BaseModel):
    id: str
    name: Optional[str]
    levelRange: Optional[LevelRange]
    pricePerTeam: Optional[int]
    matchLength: Optional[int]


class UpdateLeagueSeasonRegistration(BaseModel):
    id: str
    registrationStartDate: Optional[str]
    registrationEndDate: Optional[str]

    @validator(
        "registrationStartDate",
        "registrationEndDate",
    )
    def validate_time_format(cls, field_value):
        try:
            if field_value:
                dt = datetime.strptime(field_value, "%Y-%m-%d")
                year_str = f"{dt.year:04d}"
                month_str = f"{dt.month:02d}"
                day_str = f"{dt.day:02d}"
                return f"{year_str}-{month_str}-{day_str}"
            return None

        except ValueError as e:
            raise ValueError(f"{field_value} not in the format '%Y-%m-%d'") from e


class UpdateLeagueAndDivision(BaseModel):
    name: Optional[str]
    informationText: Optional[str]
    rulesText: Optional[str]
    profilePic: Optional[str]
    season: Optional[UpdateLeagueSeasonRegistration]
    divisions: Optional[List[Optional[UpdateLeagueDivision]]]

    class Config:
        """League info model config."""

        schema_extra = {
            "example": {
                "name": "League name",
                "informationText": "league information",
                "rulesText": "league rules",
                "profilePic": "url",
                "season": {
                    "id": "39myrc9348mrxt3794",
                    "registrationStartDate": "2023-03-20",
                    "registrationEndDate": "2023-04-28",
                },
                "divisions": [
                    {
                        "id": "39myrc9348mrxt3794",
                        "name": "division Name",
                        "pricePerTeam": 100,
                        "levelRange": {"minLevel": 1, "maxLevel": 2},
                    }
                ],
            }
        }
