from test import client

# Constants for testing
CLUB_EMAIL = "testclub3@example.com"
CLUB_PASSWORD = "testpassword"
CLUB_NAME = "Test Club"
CLUB_PHONE = "1234567890"
CLUB_PHOTO_URL = "https://www.example.com/photo.jpg"
CLUB_TIMEZONE = "Asia/Dhaka"
CLUB_CURRENCY = "USD"
CLUB_ADDRESS = "123 Test Street"
CLUB_POSTAL_CODE = 12345
CLUB_CITY = "Test City"
CLUB_STATE = "Test State"
CLUB_COUNTRY = "Test Country"

SIGNUP_CLUB_PAYLOAD = {
    "name": CLUB_NAME,
    "email": CLUB_EMAIL,
    "password": CLUB_PASSWORD,
    "phone_number": CLUB_PHONE,
    "photo_url": CLUB_PHOTO_URL,
    "timezone": CLUB_TIMEZONE,
    "currency": CLUB_CURRENCY,
    "address": CLUB_ADDRESS,
    "postal_code": CLUB_POSTAL_CODE,
    "city": CLUB_CITY,
    "state": CLUB_STATE,
    "loc": {"type": "Point", "coordinates": [12.3456, 78.9012]},
    "country": CLUB_COUNTRY,
    "parent_club_info": {
        "has_child_club": False,
        "allow_membership": True,
        "stand_alone": False,
    },
    "parentClubId": "some parent_club_id",
    "about_the_hall": "About the club",
    "organisation_name": "Organisation Name",
    "organisation_no": "Organisation Number",
    "contact": {
        "telephone": "1234567890",
        "contact_email": "contact@example.com",
        "website": "www.example.com",
        "facebook": "www.facebook.com/example",
        "twitter": "www.twitter.com/example",
    },
    "default_future_booking_days": 14,
    "opening_hours": {
        "sat": {"opening": "08:00", "closing": "23:00"},
        "sun": {"opening": "08:00", "closing": "23:00"},
        "mon": {"opening": "08:00", "closing": "23:00"},
        "tue": {"opening": "08:00", "closing": "23:00"},
        "wed": {"opening": "08:00", "closing": "23:00"},
        "thu": {"opening": "08:00", "closing": "23:00"},
        "fri": {"opening": "08:00", "closing": "23:00"},
    },
    "sports_available": {
        "padel": True,
        "tennis": True,
        "badminton": True,
        "squash": True,
        "pickleball": True,
    },
    "number_of_courts": {
        "indoor_courts": {"status": True, "total": 1},
        "outdoor_courts": {"status": True, "total": 1},
        "single_courts": {"status": True, "total": 1},
        "double_courts": {"status": False, "total": 0},
    },
    "additional_information": {
        "free_parking": True,
        "shop": True,
        "cafe_restaurant": True,
        "dressing_room": True,
        "conference_rooms": True,
        "handicapped": True,
        "rental": True,
        "other": {"other_field_1": True, "other_field_2": False},
    },
    "reward_system": {
        "enable_reward_purchase": False,
        "provide_coins_for_club_activities": False,
        "provide_coins_for_location_activities": False,
    },
}


def test_signup_club_with_email():
    headers = {
        "accept": "application/json",
    }

    response = client.post("/signup/club", json=SIGNUP_CLUB_PAYLOAD, headers=headers)
    assert response.status_code == 201
    response_data = response.json()
    assert response_data["success"] is True
    assert response_data["message"] == "Club created successfully"
    assert "_id" in response_data["user"]
