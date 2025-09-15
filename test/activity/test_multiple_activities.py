from test.helper import get_test_bookable_start_end_times

from fastapi.testclient import TestClient

from main import app

# Initialize test client
client = TestClient(app)

# Constants
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
START, END = get_test_bookable_start_end_times()


def test_get_multiple_activities_with_coach_filter():
    """Testing multiple activties filter with coach list"""
    url = f"/home/activity/?club_id={CLUB_ID}&start={START}&end={END}&coach_ids=6593f713ae5bf8c578e9ff18&coach_ids=65a774d98e03153a00bb5644"
    coach_ids = ["6593f713ae5bf8c578e9ff18", "65a774d98e03153a00bb5644"]
    response = client.get(url)
    assert response.status_code == 200
    response_data = response.json()
    actvitity_records = response_data.get("activity_records")
    assert isinstance(actvitity_records, list)
    for actvitity_record in actvitity_records:
        assert actvitity_record.get("coach_id") in coach_ids


def test_get_multiple_activities_without_coach_filter():
    """Testing multiple activties filter without coach list"""
    url = f"/home/activity/?club_id={CLUB_ID}&start={START}&end={END}"

    response = client.get(url)
    assert response.status_code == 200
    response_data = response.json()
    assert isinstance(response_data.get("activity_records"), list)


def test_get_multiple_activities_filter_with_invalid_coach_ids():
    """Testing multiple activties filter with invalid coach ids"""
    url = f"/home/activity/?club_id={CLUB_ID}&start={START}&end={END}&coach_ids=invalid"
    response = client.get(url)
    assert response.status_code == 400
