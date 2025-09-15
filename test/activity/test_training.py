from test.helper.book_activitites_helper import (
    create_a_test_training,
    delete_test_activity,
)


def book_training():
    response = create_a_test_training()
    assert response.status_code == 201
    assert response.json()["success"] is True
    assert response.json()["message"] == "Booked court successfully."
    assert "book_id" in response.json()["user"]
    assert "activity_id" in response.json()["user"]
    return response.json()["user"]["activity_id"], response.json()["user"]["book_id"]


def test_delete_training():
    test_training = create_a_test_training().json()
    test_training_record_id = test_training["user"]["book_id"]
    test_training_activity_id = test_training["user"]["book_id"]
    response = delete_test_activity(
        activity_records_id=test_training_record_id,
        activity_id=test_training_activity_id,
    )
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["message"] == "Deleted court booking(s) successfully."
    assert response.json()["user"]["_id"] == "rjLeihzwivTpZSYQ6QvbQdWYxG13"
    assert response.json()["user"]["user_type"] == "CLUB"
