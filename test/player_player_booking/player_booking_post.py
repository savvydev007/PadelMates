"""
POST APIs to search club
"""
import os
import sys

import pytest
from fastapi.testclient import TestClient

from main import app

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize test client
client = TestClient(app)

# Constants
# -User Crediental
USER = "edward.elric@gmail.com"
PASSWORD = "password"
USER_ID = "B4uEFjXmoocZqcxiyq2gnQ9X3u72"
USER_TYPE = "PLAYER"
# -Mandatory Query parameters
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"

COURT_IDS = "64259ec0811c4cb5dc27538f"
DISCOUNT_CODE = "ABC123"
TOTAL_PRICE = 100
START_DATETIME = 1836345600000
END_DATETIME = 1836432000000
PAYMENT_STATUS = "PAYMENT_SUCCESS"
# Define variables for parameters
CLUB_NAME = "Club Hamza"
PLAYER_ID = "3k6LWVAM5bQLEFJAdNmg9vZgNSn1"
LATITUDE = "23.811056"
LONGITUDE = "90.407608"
RADIUS = 200
LIMIT_REGISTERED = 2
SKIP_REGISTERED = 0
LIMIT_NON_REGISTERED = 2
SKIP_NON_REGISTERED = 0

# Define URL and Payload
# ##########################################GET_NEARBY_CLUBS####################################################
GET_NEARBY_CLUBS_URL = "/player/player_booking/nearby_clubs"
GET_NEARBY_CLUBS_PAYLOAD = {
    "sport": ["padel", "tennis"],
    "court_type": ["indoor_courts", "outdoor_courts"],
}
expected_response_get_nearby_clubs = {
    "filtered_clubs": [
        {
            "_id": "GfKXH3Rh5JOu3C27lP6Ew9LzPQq1",
            "name": "Should not be null",
            "short_name": "deleteexampleclub",
            "photo_url": None,
            "sports_available": {
                "padel": True,
                "tennis": True,
                "badminton": True,
                "squash": True,
                "pickleball": True,
                "sports_filter": [
                    "padel",
                    "tennis",
                    "badminton",
                    "squash",
                    "pickleball",
                ],
            },
            "number_of_courts": {
                "indoor_courts": {"status": True, "total": 1},
                "outdoor_courts": {"status": True, "total": 2},
                "single_courts": {"status": True, "total": 3},
                "double_courts": {"status": True, "total": 4},
                "courts_filter": [
                    "indoor_courts",
                    "outdoor_courts",
                    "single_courts",
                    "double_courts",
                ],
            },
            "timezone": "Asia/Dhaka",
            "currency": None,
            "address": "123 Dhaka, Sweden",
            "postal_code": "aef23",
            "city": "Stockholm",
            "state": "Dhaka",
            "country": "Bangladesh",
            "about_the_hall": "ABOUT THE HALL",
            "loc": {"type": "Point", "coordinates": [90.434597, 23.6938]},
            "distance_in_km": 13.274911131319858,
            "following": False,
            "gameType": None,
            "mongodb_id": None,
            "permissions": {
                "booking": True,
                "statistics": True,
                "ai_analytics": True,
                "my_club": True,
                "community": True,
                "chat": True,
                "mobile_booking": False,
            },
            "cancellation_fee": 1,
            "split_payment_fee": 1,
        },
        {
            "_id": "k6Tg5h383WROLIKNmrLKuz3WS842",
            "name": "Should not be null",
            "short_name": None,
            "photo_url": None,
            "sports_available": {
                "padel": True,
                "tennis": True,
                "badminton": False,
                "squash": True,
                "pickleball": True,
                "sports_filter": ["padel", "tennis", "squash", "pickleball"],
            },
            "number_of_courts": {
                "indoor_courts": {"status": True, "total": 1},
                "outdoor_courts": {"status": True, "total": 1},
                "single_courts": {"status": True, "total": 1},
                "double_courts": {"status": True, "total": 2},
                "courts_filter": [
                    "indoor_courts",
                    "outdoor_courts",
                    "single_courts",
                    "double_courts",
                ],
            },
            "timezone": "Asia/Dhaka",
            "currency": None,
            "address": "777, Jurain, Dhaka",
            "postal_code": "1204",
            "city": "Dhaka",
            "state": "Dhaka",
            "country": "Bangladesh",
            "about_the_hall": "Club for testing by Nahid\nTesting testing",
            "loc": {"type": "Point", "coordinates": [90.434597, 23.6938]},
            "distance_in_km": 13.274911131319858,
            "following": False,
            "gameType": None,
            "mongodb_id": None,
            "permissions": {
                "booking": True,
                "statistics": True,
                "ai_analytics": True,
                "my_club": True,
                "community": True,
                "chat": True,
                "mobile_booking": False,
            },
            "cancellation_fee": 1,
            "split_payment_fee": 1,
        },
    ]
}
# ###########################################SERACH_NEARBY_CLUBS###############################################
SEARCH_NEARBY_CLUBS_URL = "/player/player_booking/search_nearby_clubs"
SEARCH_NEARBY_CLUBS_PAYLOAD = {
    "sport": ["padel", "tennis"],
    "court_type": ["indoor_courts", "outdoor_courts"],
}
# #############################################SEARCH_CLUBS######################################################
SEARCH_CLUBS_URL = "/player/player_booking/search_clubs"
SEARCH_CLUBS_PAYLOAD = {
    "sport": ["padel", "tennis"],
    "court_type": ["indoor_courts", "outdoor_courts"],
}
expected_search_payload = {
    "total_clubs": 1,
    "searched_clubs": [
        {
            "_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
            "name": "Club hamza",
            "photo_url": "https://uploads.padelmates.co/images/9a5bfc09-2aac-45ce-980e-c7a9447d82e4.jpg",
            "sports_available": {
                "padel": True,
                "tennis": True,
                "badminton": True,
                "squash": True,
                "pickleball": True,
                "sports_filter": [
                    "padel",
                    "tennis",
                    "badminton",
                    "squash",
                    "pickleball",
                ],
            },
            "number_of_courts": {
                "indoor_courts": {"status": True, "total": 5},
                "outdoor_courts": {"status": True, "total": 3},
                "single_courts": {"status": True, "total": 3},
                "double_courts": {"status": True, "total": 12},
                "courts_filter": [
                    "indoor_courts",
                    "outdoor_courts",
                    "single_courts",
                    "double_courts",
                ],
            },
            "timezone": "Europe/Stockholm",
            "currency": "GBP",
            "address": "Testing 1234 test address",
            "postal_code": "12344sdK",
            "city": "Stockholm",
            "state": "Dhar",
            "country": "Oman",
            "loc": {"type": "Point", "coordinates": [90.407608, 23.811056]},
            "about_the_hall": "Test Account New, Specially for the testinmnbm",
        }
    ],
}
# #############################GET_AVAILABLE_SLOTS_WITH_PRICES#####################################################
GET_AVAILABLE_SLOTS_WITH_PRICES_URL = "/player/player_booking/slot_prices"
GET_AVAILABLE_SLOTS_WITH_PRICES_PAYLOAD = {
    "club_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
    "court_id": "6499850339d71bd6c38d1e08",
    "price_list_id": "649985768db3b8f09f8d1d88",
    "start_datetime": START_DATETIME,
    "end_datetime": END_DATETIME,
}
expected_response_avaliable_slots_with_price = {
    "available_slots": [
        {
            "slot_id": "6499b16bf6237802ffff3f48",
            "price": 500.0,
            "interval_prices": [
                {"duration": 60, "price": 500.0},
                {"duration": 90, "price": 750.0},
                {"duration": 120, "price": 1000.0},
                {"duration": 150, "price": 1250.0},
            ],
            "start_datetime": 1836406800000,
            "end_datetime": 1836426600000,
        },
        {
            "slot_id": "649985707b87c03d148d1d2e",
            "price": 136.54122,
            "interval_prices": [
                {"duration": 60, "price": 136.54122},
                {"duration": 90, "price": 204.81183000000001},
                {"duration": 120, "price": 273.08244},
                {"duration": 150, "price": 341.35305000000005},
            ],
            "start_datetime": 1836349200000,
            "end_datetime": 1836385200000,
        },
        {
            "slot_id": "649985707b87c03d148d1d2e",
            "price": 136.54122,
            "interval_prices": [
                {"duration": 60, "price": 136.54122},
                {"duration": 90, "price": 204.81183000000001},
                {"duration": 120, "price": 273.08244},
                {"duration": 150, "price": 341.35305000000005},
            ],
            "start_datetime": 1836385200000,
            "end_datetime": 1836392400000,
        },
    ]
}

# ##########################################SEARCH_NEARBY_CLUBS_V2#################################################
SEARCH_NEARBY_CLUBS_V2_URL = "player/player_booking/v2/search_nearby_clubs"
SEARCH_NEARBY_CLUBS_V2_PAYLOAD = {
    "sport": ["padel", "tennis"],
    "court_type": ["indoor_courts", "outdoor_courts"],
}
expected_response_search_nearby_clubs_v2 = {
    "total_clubs": 1,
    "searched_clubs": [
        {
            "_id": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
            "name": "Club hamza",
            "short_name": "clubhamza",
            "photo_url": "https://uploads.padelmates.co/images/9a5bfc09-2aac-45ce-980e-c7a9447d82e4.jpg",
            "sports_available": {
                "padel": True,
                "tennis": True,
                "badminton": True,
                "squash": True,
                "pickleball": True,
                "sports_filter": [
                    "padel",
                    "tennis",
                    "badminton",
                    "squash",
                    "pickleball",
                ],
            },
            "number_of_courts": {
                "indoor_courts": {"status": True, "total": 5},
                "outdoor_courts": {"status": True, "total": 3},
                "single_courts": {"status": True, "total": 3},
                "double_courts": {"status": True, "total": 12},
                "courts_filter": [
                    "indoor_courts",
                    "outdoor_courts",
                    "single_courts",
                    "double_courts",
                ],
            },
            "timezone": "Europe/Stockholm",
            "currency": "GBP",
            "address": "Testing 1234 test address",
            "postal_code": "12344sdK",
            "city": "Stockholm",
            "state": "Dhar",
            "country": "Oman",
            "about_the_hall": "Test Account New, Specially for the testinmnbm",
            "loc": {"type": "Point", "coordinates": [90.407608, 23.811056]},
            "distance_in_km": 0.0,
            "following": False,
            "gameType": None,
            "mongodb_id": None,
            "permissions": {
                "booking": True,
                "statistics": True,
                "ai_analytics": True,
                "my_club": True,
                "community": True,
                "chat": True,
                "mobile_booking": True,
            },
            "cancellation_fee": 1,
            "split_payment_fee": 0.25,
        }
    ],
}


def generate_token():
    user = USER
    password = PASSWORD
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    token = response.json()["user"]["jwt"]
    return token


@pytest.mark.parametrize("url", ["/player/player_booking/"])
def test_player_booking_crud(url):
    token = generate_token()
    headers = {"accept": "application/json", "Authorization": f"Bearer {token}"}

    # GET_NEARBY_CLUBS
    response_nearby_clubs = client.post(
        url=f"{GET_NEARBY_CLUBS_URL}?radius=20&player_id={PLAYER_ID}&latitude={LATITUDE}&longitude={LONGITUDE}&limit_for_registered={LIMIT_REGISTERED}&skip_for_registered={SKIP_REGISTERED}&limit_for_non_registered={LIMIT_NON_REGISTERED}&skip_for_non_registered={SKIP_NON_REGISTERED}",
        headers=headers,
        json=GET_NEARBY_CLUBS_PAYLOAD,
    )
    assert response_nearby_clubs.status_code == 200
    assert response_nearby_clubs.headers["Content-Type"] == "application/json"
    assert response_nearby_clubs.json() == expected_response_get_nearby_clubs

    # SEARCH_CLUBS
    reponse_search_club = client.post(
        url=f"{SEARCH_CLUBS_URL}?search_club_name={CLUB_NAME}&limit=0&skip=0",
        headers=headers,
        json=SEARCH_CLUBS_PAYLOAD,
    )
    assert reponse_search_club.status_code == 200
    assert reponse_search_club.headers["Content-Type"] == "application/json"
    assert reponse_search_club.json() == expected_search_payload

    # GET_AVAILABLE_SLOTS_WITH_PRICES
    response_get_available_slots_with_prices = client.post(
        url=f"{GET_AVAILABLE_SLOTS_WITH_PRICES_URL}?search_club_name={CLUB_NAME}&limit=0&skip=0",
        headers=headers,
        json=GET_AVAILABLE_SLOTS_WITH_PRICES_PAYLOAD,
    )
    assert response_get_available_slots_with_prices.status_code == 200
    assert (
        response_get_available_slots_with_prices.headers["Content-Type"]
        == "application/json"
    )
    assert (
        response_get_available_slots_with_prices.json()
        == expected_response_avaliable_slots_with_price
    )

    # SEARCH_NEARBY_CLUBS_V2
    response_search_nearby_clubs_v2 = client.post(
        url=f"{SEARCH_NEARBY_CLUBS_V2_URL}?search_club_name={CLUB_NAME}&player_id={PLAYER_ID}&latitude={LATITUDE}&longitude={LONGITUDE}&limit_for_registered={LIMIT_REGISTERED}",
        headers=headers,
        json=SEARCH_NEARBY_CLUBS_V2_PAYLOAD,
    )
    assert response_search_nearby_clubs_v2.status_code == 200
    assert response_search_nearby_clubs_v2.headers["Content-Type"] == "application/json"
    assert (
        response_search_nearby_clubs_v2.json()
        == expected_response_search_nearby_clubs_v2
    )
