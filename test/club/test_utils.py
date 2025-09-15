from internal.activity.notification import get_formatted_datetime


def test_get_formatted_datetime():
    # Test case 1: Valid timestamp, default timezone (UTC)
    assert get_formatted_datetime(1672531199000) == "2022-12-31 23:59"

    # Test case 2: Valid timestamp, specific timezone
    assert (
        get_formatted_datetime(1672531199000, "America/New_York") == "2022-12-31 18:59"
    )

    # Test case 3: Valid timestamp, different specific timezone
    assert get_formatted_datetime(1672531199000, "Asia/Tokyo") == "2023-01-01 08:59"

    # Test case 4: None timestamp
    assert get_formatted_datetime(None) is None

    # Test case 5: Valid timestamp, timezone with daylight saving
    assert (
        get_formatted_datetime(1622505600000, "America/Los_Angeles")
        == "2021-05-31 17:00"
    )

    # Test case 6: Valid timestamp, timezone without daylight saving
    assert get_formatted_datetime(1622505600000, "Europe/London") == "2021-06-01 01:00"

    # Test case 7: Beginning of epoch time
    assert get_formatted_datetime(0) == "1970-01-01 00:00"

    # Test case 8: Far future timestamp
    assert get_formatted_datetime(32503680000000) == "3000-01-01 00:00"

    # Test case 9: Timestamp before epoch time
    assert get_formatted_datetime(-62135596800000) == "0001-01-01 00:00"

    # Test case 10: Valid timestamp, timezone with non-standard offset
    assert get_formatted_datetime(1672531199000, "Asia/Kathmandu") == "2023-01-01 05:44"
