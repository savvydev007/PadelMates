from datetime import datetime, timezone

from fastapi.testclient import TestClient

from main import app

# Initialize test client
client = TestClient(app)

# Constants
CLUB_ID = "rjLeihzwivTpZSYQ6QvbQdWYxG13"
COACH_ID = "6593f713ae5bf8c578e9ff18"
ACTIVITY_TYPE = "Training"
LIMIT = 20


def test_get_all_activities_filter():
    start = 1708387200000
    end = 1808646399000
    skip = -1
    url = f"/home/activity/training?club_id={CLUB_ID}&start={start}&end={end}&coach_id={COACH_ID}&activity_type={ACTIVITY_TYPE}&limit={LIMIT}&skip={skip}"
    response = client.get(url)
    assert response.status_code == 200
    response_data = response.json()
    assert isinstance(response_data, list)


def test_get_all_activities_filter_v2():
    skip = -1
    url = f"/home/activity/filtered_activities?club_id={CLUB_ID}&coach_id={COACH_ID}&activity_type={ACTIVITY_TYPE}&limit={LIMIT}&skip={skip}"
    response = client.get(url)
    assert response.status_code == 200
    response_data = response.json()
    assert isinstance(response_data.get("activities"), list)
    assert isinstance(response_data.get("total_upcoming_activities"), int)
    assert isinstance(response_data.get("total_activities"), int)
    assert isinstance(response_data.get("number_of_pages"), int)
    now = datetime.now(timezone.utc)
    today_time = (
        int(
            datetime(
                now.year, now.month, now.day, 0, 0, 0, tzinfo=timezone.utc
            ).timestamp()
        )
        * 1000
    )

    if response_data.get("number_of_pages") > 1:
        assert response_data.get("total_activities") // LIMIT == response_data.get(
            "number_of_pages"
        )
    else:
        assert response_data.get("total_activities") < LIMIT
    old_activities = response_data.get("activities")[0 : abs(skip)]
    activities_today_and_upcoming = response_data.get("activities")[
        abs(skip) : LIMIT + 1
    ]
    for old_activity in old_activities:
        assert today_time > old_activity.get("start_datetime")
    for activity in activities_today_and_upcoming:
        assert today_time <= activity.get("start_datetime")
