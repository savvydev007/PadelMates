from typing import List, Optional

from pydantic import Field

from CONSTANTS import LEAGUE_TYPE
from schemas import CreateLeagueDivision, LeagueSeason
from schemas.generic import ObjectIdStr


class UpdateSeasonDivision(CreateLeagueDivision):
    id: Optional[ObjectIdStr]


class UpdateSeason(LeagueSeason):
    name: Optional[str] = Field(min_length=3, max_length=100)
    informationText: Optional[str]
    rulesText: Optional[str]
    profilePic: Optional[str]
    leagueType: Optional[LEAGUE_TYPE] = Field(default="NORMAL")
    divisions: List[Optional[UpdateSeasonDivision]] = Field(default_factory=list)

    class Config:
        """League info model config."""

        schema_extra = {
            "example": {
                "name": "League name",
                "informationText": "league information",
                "rulesText": "league rules",
                "profilePic": "url",
                "leagueType": "NORMAL",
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
                        "id": "65529c7ff5f3ce464027038a",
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
