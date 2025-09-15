from test import client

import pytest
from bson import ObjectId

from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client

CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
BatMan = "jOX4Dz7Vsddh0z0b7NhqZ2J6zNi2"
SpiderMan = "LNNK04X34naCozya5h07DUri98D2"
IronMan = "KOQWExPRWlfr49VydoDHR1L4JHE2"
JabidHasan = "2Idnpibvp5d7frcZw2EvIGSvi443"
VikasRana = "DrvRkusXTbhX4pR8V8FIFJRi0mj1"
START_DATETIME = 1979772200000
END_DATETIME = 1979858600000
ACITITY_RECORDS_ID = "665ebebdd696d391b1d6a5c8"
RECURRING = False
REQUEST_BODY = {
    "player_ids": [[BatMan], [SpiderMan], [IronMan], [JabidHasan]],
    "credit_refund_amount": [],
}
REQUEST_BODY_DEL = [[BatMan], [SpiderMan], [IronMan], [JabidHasan]]

CREATE_MATCH_ACTIVITY_PAYLAOD = {
    "activity": "Match",
    "court_ids": ["64259ec0811c4cb5dc27538f"],
    "match_type": "Double",
    "creator_type": "clubs",
    "created_by": "rjLeihzwivTpZSYQ6QvbQdWYxG13",
    "managed_by": "6431218c4eb075671ee34102",
    "min_level": 1,
    "max_level": 10,
    "total_price": 100,
    "discount": 10,
    "payment": "PAY DIRECT",
    "payment_per_person": 25,
    "member_price": 20,
    "code": "1234#",
    "group_id": "group_id_64259ec0811c4cb",
    "info": "Test run for creating non recurrent Match",
    "start_datetime": START_DATETIME,
    "stop_datetime": END_DATETIME,
    "recurrent": {"status": False},
}


def generate_token():
    user = "hamzaclub@gmail.com"
    password = "123123"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")


@pytest.mark.parametrize(
    "url",
    [
        f"/home/activity/add_player?activity_records_id={ACITITY_RECORDS_ID}&club_id={CLUB_ID}&recurring={RECURRING}"
    ],
)
def test_add_player_to_match(url):
    token = generate_token()
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    # create_activity_url = f"/home/activity/match/crud?club_id={CLUB_ID}"
    # create_response = client.post(
    #     create_activity_url, json=CREATE_MATCH_ACTIVITY_PAYLAOD, headers=headers
    # )
    # ACITITY_RECORDS_ID = create_response.json()["user"]["book_id"]

    url_add_player = f"/home/activity/add_player?activity_records_id={ACITITY_RECORDS_ID}&club_id={CLUB_ID}&recurring{RECURRING}"
    response = client.patch(url_add_player, json=REQUEST_BODY, headers=headers)
    assert response.status_code == 200
    assert response.json()["status_code"] == 201
    assert response.json()["success"] is True
    assert response.json()["message"] == "Players added successfully."
    assert response.json()["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"


@pytest.mark.parametrize(
    "player_id",
    REQUEST_BODY_DEL,
)
def test_remove_player_to_match(player_id):
    token = generate_token()
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    url_remove_player = f"/home/activity/remove_player?activity_records_id={ACITITY_RECORDS_ID}&player_id={player_id[0]}&refund=false&club_id={CLUB_ID}"
    response = client.patch(url_remove_player, headers=headers)
    assert response.status_code == 200
    assert response.json()["status_code"] == 200
    assert response.json()["success"] is True
