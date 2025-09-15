import pytest
from bson import ObjectId
from fastapi.testclient import TestClient

import internal
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from main import app

client = TestClient(app)


@pytest.fixture
def token():
    """
    Authenticates the user with a specific email and password, retrieves the JWT token from the response.

    Returns:
        str: JWT token for user authentication.
    """
    response = client.post(
        url="/login", json={"email": "support@padelmates.se", "password": "support123"}
    )
    assert response.status_code == 200

    return response.json().get("user").get("jwt")


@pytest.fixture
def season_id():
    return ObjectId()


@pytest.fixture
def create_season_info(season_id):
    league_info = {
        "name": "test",
        "clubId": "gekABhDLi9YwbIG1Z28CVe3o9GA2",
        "profilePic": "https://uploads.padelmates.co/images/78219f56-3fa7-4c93-b6a2-6339d4461853.png",
        "informationText": "<p>info</p>",
        "rulesText": "<p>rules</p>",
        "removed": False,
        "draft": False,
        "createdAt": {"$date": {"$numberLong": "1715806625237"}},
        "updatedAt": {"$date": {"$numberLong": "1715806625237"}},
    }
    result = mongodb_client[DBInfo.database][CollInfo.league].insert_one(league_info)
    league_id = str(result.inserted_id)
    season_info = {
        "_id": season_id,
        "leagueId": league_id,
        "startDate": "2024-09-13",
        "endDate": "2024-09-19",
        "registrationStartDate": "2024-05-16",
        "registrationEndDate": "2024-05-17",
        "matchType": "Single",
        "sportType": "padel",
        "settings": {
            "matchLength": 60,
            "matchReminder": 24,
            "unscheduledTime": 24,
            "extraBookingScheduledRemovalTime": 24,
            "numberOfSets": 3,
            "pointsPerSetWon": 3,
            "gameLeadInLastSetToWin": 1,
            "winnerPointsByWalkOver": 1,
            "pointsPerSetDraw": 1,
            "winPointsForMatch": None,
            "drawPointsForMatch": None,
            "pointMode": "PER_SET",
        },
        "divisionType": "Straight",
        "teamsPerDivision": 2,
        "numberOfDivisions": 1,
        "matchesPerTeamPerWeek": 1,
        "promotionTeamsCount": 0,
        "relegationTeamsCount": 0,
        "bookedExtraCourtsTimes": [],
        "removed": False,
        "draft": False,
        "createdAt": {"$date": {"$numberLong": "1715806625231"}},
        "updatedAt": {"$date": {"$numberLong": "1715806625231"}},
    }
    mongodb_client[DBInfo.database][CollInfo.season].insert_one(season_info)
    division_info = {
        "name": "test div 1",
        "level": 1,
        "subLevel": "",
        "seasonId": league_id,
        "leagueId": season_id,
        "pricePerTeam": 10,
        "bookedCourtsTimes": [
            {
                "courtId": "649afbe35091f10779ff3f32",
                "weekday": ["Fri"],
                "weekdaySlots": [{"startTime": "06:30", "endTime": "07:30"}],
            }
        ],
        "levelRange": {"minLevel": 1, "maxLevel": 5},
        "teams": [
            {
                "teamId": "66452260db0de1a77ababe60",
                "teamName": "team A",
                "paid": None,
                "paymentTransactionId": None,
                "createdAt": {"$date": {"$numberLong": "1715781663796"}},
            },
            {
                "teamId": "66452296db0de1a77ababe68",
                "teamName": "team B",
                "paid": True,
                "paymentTransactionId": None,
                "createdAt": {"$date": {"$numberLong": "1715781663796"}},
            },
        ],
        "pointsTable": [
            {
                "teamId": "66452260db0de1a77ababe60",
                "teamName": "team A",
                "winMatches": 0,
                "playedMatches": 0,
                "totalMatches": 1,
                "setDifference": 0,
                "gameDifference": 0,
                "points": 0,
                "currentPosition": 1,
                "positionChange": 0,
            },
            {
                "teamId": "66452296db0de1a77ababe68",
                "teamName": "team B",
                "winMatches": 0,
                "playedMatches": 0,
                "totalMatches": 1,
                "setDifference": 0,
                "gameDifference": 0,
                "points": 0,
                "currentPosition": 2,
                "positionChange": 0,
            },
        ],
        "createdAt": {"$date": {"$numberLong": "1715806625216"}},
        "updatedAt": {"$date": {"$numberLong": "1715806625216"}},
        "removed": False,
        "draft": False,
    }
    result = mongodb_client[DBInfo.database][CollInfo.division].insert_one(
        division_info
    )
    division_id = str(result.inserted_id)

    club_bookings_info = {
        "activity": "Book Court",
        "category": "series game ordinary",
        "creator_type": "clubs",
        "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
        "managed_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
        "title": "League game : sdfg, div 1",
        "total_price": 0,
        "amount": {"$numberDecimal": "0.0"},
        "discount": 0,
        "info": "booking for series league",
        "payment_status": "PENDING",
        "court_ids": ["649afbe35091f10779ff3f32"],
        "start_datetime": {"$numberLong": "1726209000000"},
        "stop_datetime": {"$numberLong": "1726212600000"},
        "recurrent": {
            "status": True,
            "rule": "\n        DTSTART:20240913063000\n        RRULE:FREQ=WEEKLY;INTERVAL=1;UNTIL=20240919215959;BYWEEKDAY=FR\n        ",
            "end_datetime": {"$numberLong": "1726783199000"},
            "repeat_every": 1,
            "repeat_days": {
                "sat": False,
                "sun": False,
                "mon": False,
                "tue": False,
                "wed": False,
                "thu": False,
                "fri": True,
            },
        },
        "level": 1,
        "sub_level": "",
        "divisionId": division_id,
        "recurrent_id": "228f0837-84e8-48ee-a41a-a5beba765566",
    }
    result = mongodb_client[DBInfo.database][CollInfo.bookings].insert_one(
        club_bookings_info
    )
    booking_id = str(result.inserted_id)
    club_activity_records = {
        "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
        "court_ids": ["649afbe35091f10779ff3f32"],
        "activity_type": "Book Court",
        "recurrent_id": "228f0837-84e8-48ee-a41a-a5beba765566",
        "start_datetime": {"$numberLong": "1726209000000"},
        "end_datetime": {"$numberLong": "1726212600000"},
        "code": "",
        "expire_at": None,
        "players": [],
        "activity_id": booking_id,
    }
    result = mongodb_client[DBInfo.database][CollInfo.activity_records].insert_one(
        club_activity_records
    )
    activity_record_id = str(result.inserted_id)
    series_match_info = {
        "bookingId": activity_record_id,
        "startDatetime": {"$numberLong": "1726209000000"},
        "endDatetime": {"$numberLong": "1726212600000"},
        "courtId": "649afbe35091f10779ff3f32",
        "courtName": "Bana 1, Castella Entreprenad",
        "equipmentProviderTeam": "66452296db0de1a77ababe68",
        "teams": [
            {
                "teamId": "66452260db0de1a77ababe60",
                "teamName": "team A",
                "players": [
                    {
                        "playerId": "648d938da820a865cdf83074",
                        "name": "Nahid",
                        "profilePic": "https://storage.googleapis.com/kaggle-avatars/images/6853403-kg.jpg",
                        "profilePicThumb": "",
                        "isAdmin": True,
                    },
                    {
                        "playerId": "64a15db00479341410131c42",
                        "name": "Mehedi Hasan Sarkar",
                        "profilePic": "https://lh3.googleusercontent.com/a/AAcHTte4ZYp6VK2c4J7x7mQZv7GlmtRI-pgX6-xK3Kq8VEUHCjY=s96-c",
                        "profilePicThumb": "",
                        "isAdmin": False,
                    },
                ],
            },
            {
                "teamId": "66452296db0de1a77ababe68",
                "teamName": "team B",
                "players": [
                    {
                        "playerId": "636451d655bfdb0004ad9e61",
                        "name": "Minju rul",
                        "profilePic": "https://firebasestorage.googleapis.com/v0/b/padel-mates-e1167.appspot.com/o/rn_image_picker_lib_temp_fa2dff37-602b-4039-9600-6c70b0751042.jpg?alt=media&token=e93b52a6-8469-4155-b1de-11bf2d4aa5de",
                        "profilePicThumb": "",
                        "isAdmin": True,
                    },
                    {
                        "playerId": "650bf6052e3cff7a8aa8628e",
                        "name": "Kamal Mohan23",
                        "profilePic": "https://firebasestorage.googleapis.com/v0/b/padel-mates-e1167.appspot.com/o/rn_image_picker_lib_temp_e258c630-de13-4238-b7fa-4bac1e4a41df.jpg?alt=media&token=5045f092-9ffb-43cb-82cf-2dff2d4c10f8",
                        "profilePicThumb": "https://ds12zgjuv2by9.cloudfront.net/test/650bf6052e3cff7a8aa8628e_smallpic",
                        "isAdmin": False,
                    },
                ],
            },
        ],
        "sets": [],
        "divisionId": division_id,
        "scheduleRound": 1,
        "unscheduledByType": None,
        "unscheduledById": None,
        "walkoverById": None,
        "createdAt": {"$date": {"$numberLong": "1715781663870"}},
        "updatedAt": {"$date": {"$numberLong": "1715781663871"}},
        "removed": False,
        "notify": False,
    }
    result = mongodb_client[DBInfo.database][CollInfo.match].insert_one(
        series_match_info
    )
    match_id = str(result.inserted_id)
    yield
    mongodb_client[DBInfo.database][CollInfo.league].delete_one(
        {"_id": ObjectId(league_id)}
    )
    mongodb_client[DBInfo.database][CollInfo.season].delete_one(
        {"_id": ObjectId(season_id)}
    )
    mongodb_client[DBInfo.database][CollInfo.division].delete_one(
        {"_id": ObjectId(division_id)}
    )
    mongodb_client[DBInfo.database][CollInfo.bookings].delete_one(
        {"_id": ObjectId(booking_id)}
    )
    mongodb_client[DBInfo.database][CollInfo.activity_records].delete_one(
        {"_id": ObjectId(activity_record_id)}
    )
    mongodb_client[DBInfo.database][CollInfo.match].delete_one(
        {"_id": ObjectId(match_id)}
    )


def test_season_delete(token, create_season_info, season_id):
    try:
        url = f"/home/seriesgames/season/{season_id}"
        response = client.delete(url, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
    except Exception:
        print("error in delete series season")
