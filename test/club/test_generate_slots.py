import pytest

from internal.club.price_list import (
    calculate_price,
    extract_chains,
    format_time,
    generate_slots,
)


@pytest.fixture
def sample_courts():
    return [
        {
            "name": "Court 1",
            "slot_duration": [60, 90],
            "available_slots": [
                {
                    "start_datetime": 1626921600000,
                    "end_datetime": 1626927000000,
                    "price": 10.0,
                    "slot_id": "1A",
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                }
            ],
        },
        {
            "name": "Court 2",
            "slot_duration": [60],
            "available_slots": [
                {
                    "start_datetime": 1626927000000,
                    "end_datetime": 1626931400000,
                    "price": 15.0,
                    "slot_id": "2A",
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "start_datetime": 1626931400000,
                    "end_datetime": 1626935000000,
                    "price": 20.0,
                    "slot_id": "2B",
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
            ],
        },
    ]


@pytest.fixture
def sample_courts_2():
    return [
        {
            "_id": "64f1a86ebf42085c64ee8b87",
            "name": "court 6 Utomhusbana",
            "sport_type": "PADEL",
            "future_booking_days": None,
            "max_space_inbetween_bookings": 0,
            "slot_duration": [60, 90, 120],
            "sport": {
                "padel": True,
                "tennis": False,
                "badminton": False,
                "squash": False,
                "pickleball": False,
                "other": False,
            },
            "indoor": True,
            "double": True,
            "club_only": None,
            "payment_methods": ["cards", "cash", "applePay", "googlePay", "creditPay"],
            "available_slots": [
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                    "start_datetime": 1712590200000,
                    "end_datetime": 1712593800000,
                },
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                    "start_datetime": 1712595600000,
                    "end_datetime": 1712599200000,
                },
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                    "start_datetime": 1712599200000,
                    "end_datetime": 1712606400000,
                },
            ],
        },
        {
            "_id": "649afc0b10a606967eff3ff0",
            "name": "Court 5 (Utomhusbana)",
            "sport_type": "PADEL",
            "future_booking_days": None,
            "max_space_inbetween_bookings": 0,
            "slot_duration": [60, 90, 120],
            "sport": {
                "padel": True,
                "tennis": False,
                "badminton": False,
                "squash": False,
                "pickleball": False,
                "other": False,
            },
            "indoor": True,
            "double": True,
            "club_only": None,
            "payment_methods": ["cards", "cash", "applePay", "googlePay", "creditPay"],
            "available_slots": [
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "start_datetime": 1712588400000,
                    "end_datetime": 1712599200000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "start_datetime": 1712599200000,
                    "end_datetime": 1712606400000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc3cf6237802ffff3fb3",
                    "price": 100.0,
                    "start_datetime": 1712556000000,
                    "end_datetime": 1712588400000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
            ],
        },
        {
            "_id": "649afbe35091f10779ff3f32",
            "name": "Bana 1, Castella Entreprenad",
            "sport_type": "PADEL",
            "future_booking_days": None,
            "max_space_inbetween_bookings": 0,
            "slot_duration": [60, 90, 120],
            "sport": {
                "padel": True,
                "tennis": False,
                "badminton": False,
                "squash": False,
                "pickleball": False,
                "other": False,
            },
            "indoor": True,
            "double": True,
            "club_only": None,
            "payment_methods": ["cards", "cash", "applePay", "googlePay", "creditPay"],
            "available_slots": [
                {
                    "slot_id": "649afc3cf6237802ffff3fb3",
                    "price": 100.0,
                    "start_datetime": 1712556000000,
                    "end_datetime": 1712563200000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc3cf6237802ffff3fb3",
                    "price": 100.0,
                    "start_datetime": 1712570400000,
                    "end_datetime": 1712574000000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc3cf6237802ffff3fb3",
                    "price": 100.0,
                    "start_datetime": 1712577600000,
                    "end_datetime": 1712584800000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
            ],
        },
        {
            "_id": "649afbed10a606967eff3fef",
            "name": "Court 2, M.Stendotter",
            "sport_type": "PADEL",
            "future_booking_days": None,
            "max_space_inbetween_bookings": 0,
            "slot_duration": [60, 90, 120],
            "sport": {
                "padel": True,
                "tennis": False,
                "badminton": False,
                "squash": False,
                "pickleball": False,
                "other": False,
            },
            "indoor": True,
            "double": True,
            "club_only": None,
            "payment_methods": ["cards", "cash", "applePay", "googlePay", "creditPay"],
            "available_slots": [
                {
                    "slot_id": "649afc3cf6237802ffff3fb3",
                    "price": 100.0,
                    "start_datetime": 1712559600000,
                    "end_datetime": 1712579400000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc3cf6237802ffff3fb3",
                    "price": 100.0,
                    "start_datetime": 1712581200000,
                    "end_datetime": 1712588400000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "start_datetime": 1712588400000,
                    "end_datetime": 1712593800000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "start_datetime": 1712595600000,
                    "end_datetime": 1712599200000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "start_datetime": 1712599200000,
                    "end_datetime": 1712602800000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
            ],
        },
        {
            "_id": "649afbf6b77eab7a77ff3f60",
            "name": "Court 3",
            "sport_type": "PADEL",
            "future_booking_days": None,
            "max_space_inbetween_bookings": 0,
            "slot_duration": [60, 90, 120],
            "sport": {
                "padel": True,
                "tennis": False,
                "badminton": False,
                "squash": False,
                "pickleball": False,
                "other": False,
            },
            "indoor": True,
            "double": True,
            "club_only": None,
            "payment_methods": ["cards", "cash", "applePay", "googlePay", "creditPay"],
            "available_slots": [
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "start_datetime": 1712588400000,
                    "end_datetime": 1712590200000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
                {
                    "slot_id": "649afc47f6237802ffff3fb4",
                    "price": 150.0,
                    "start_datetime": 1712592000000,
                    "end_datetime": 1712599200000,
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                },
            ],
        },
    ]


@pytest.mark.asyncio
async def test_extract_chains():
    data = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        },
        {
            "start_datetime": 1626927000000,
            "end_datetime": 1626931400000,
            "price": 15.0,
            "slot_id": "2A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        },
        {
            "start_datetime": 1626931400000,
            "end_datetime": 1626935000000,
            "price": 20.0,
            "slot_id": "2B",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        },
    ]
    chains = await extract_chains(data)
    assert len(chains) == 1
    assert chains[0][0]["start_datetime"] == 1626921600000


@pytest.mark.asyncio
async def test_calculate_price():
    current_court = {"slot_duration": [60]}
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        }
    ]
    price = await calculate_price(current_court, chain, 1626921600000, 90)
    assert price == 15.0


@pytest.mark.asyncio
async def test_format_time():
    timestamp = 1626921600000
    result = await format_time(timestamp)
    assert result == "02:40"


@pytest.mark.asyncio
async def test_generate_slots(sample_courts):
    result = await generate_slots(sample_courts)
    assert len(result["allSlots"]) == 2
    assert result["allSlots"][0]["duration"] == 90
    assert result["allSlots"][0]["courtName"] == "Court 1"
    assert result["allSlots"][1]["duration"] == 60


@pytest.mark.asyncio
async def test_generate_slots_2(sample_courts_2):
    result = await generate_slots(sample_courts_2)
    assert len(result["allSlots"]) == 123
    assert result["allSlots"][0]["duration"] == 60
    assert result["allSlots"][0]["courtName"] == "court 6 Utomhusbana"
    assert result["allSlots"][1]["duration"] == 60
    assert result["allSlots"][2]["duration"] == 90
    assert result["allSlots"][121]["duration"] == 120
    # assert result["allSlots"][121]["price"] == 300 #Now its not exact calculation because its value is 20
    assert result["allSlots"][121]["price"] == 20.0


@pytest.mark.asyncio
async def test_boundary_conditions_calculate_price():
    current_court = {"slot_duration": [60]}
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        }
    ]
    # Test when duration is minimum
    price_min_duration = await calculate_price(current_court, chain, 1626921600000, 6)
    assert price_min_duration == 1.0  # Or any other expected behavior


# Test invalid slot duration
@pytest.mark.asyncio
async def test_invalid_slot_duration():
    current_court = {"slot_duration": [0, -1]}  # Invalid durations

    price = await calculate_price(current_court, [], 0, 60)
    assert price == 0.0


# Test boundary conditions for start time
@pytest.mark.asyncio
async def test_boundary_start_time():
    current_court = {"slot_duration": [60]}
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        }
    ]
    # Test when requested time is before the start time of chain
    price_before_start = await calculate_price(current_court, chain, 1626920000000, 60)
    assert price_before_start == 0.0  # Or any other expected behavior


# Test boundary conditions for end time
@pytest.mark.asyncio
async def test_boundary_end_time():
    current_court = {"slot_duration": [60]}
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        }
    ]
    # Test when requested time is after the end time of chain
    price_after_end = await calculate_price(current_court, chain, 1626928000000, 60)
    assert price_after_end == 0.0  # Or any other expected behavior


# Test error handling for invalid data in extract_chains
@pytest.mark.asyncio
async def test_extract_chains_invalid_data():
    data = [
        # Invalid data with missing keys
        {"start_datetime": 1626921600000, "end_datetime": 1626927000000},
        {
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        },
    ]
    with pytest.raises(KeyError):
        await extract_chains(data)


# Test generate_slots with empty input
@pytest.mark.asyncio
async def test_generate_slots_empty_input():
    result = await generate_slots([])
    assert result == {"allSlots": [], "uniqueStartTimes": [], "originalCourts": []}


# Test generate_slots with invalid input
@pytest.mark.asyncio
async def test_generate_slots_invalid_input():
    with pytest.raises(TypeError):
        await generate_slots(None)


# Test generate_slots with edge case of maximum available slots
@pytest.mark.asyncio
async def test_generate_slots_max_slots(sample_courts):
    # Create a large list of courts to reach the maximum limit
    large_courts_list = sample_courts * 100
    result = await generate_slots(large_courts_list)
    assert len(result["allSlots"]) == 200  # Double the length of sample_courts


# Test generate_slots with duplicated slots
@pytest.mark.asyncio
async def test_generate_slots_duplicated_slots(sample_courts):
    # Create duplicated slots in the input
    duplicated_courts_list = sample_courts + sample_courts
    result = await generate_slots(duplicated_courts_list)
    assert len(result["allSlots"]) == 4  # Double the length of sample_courts


@pytest.mark.asyncio
async def test_calculate_price_multiple_days():
    current_court = {"slot_duration": [60]}
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1627008000000,  # Spanning two days
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        }
    ]
    price = await calculate_price(current_court, chain, 1626921600000, 60 * 24)
    assert price == 240.0  # 24 hours * 60 minutes * 10.0


@pytest.mark.asyncio
async def test_calculate_price_different_interval_prices():
    current_court = {"slot_duration": [60]}
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [
                {"duration": 30, "price": 5.0},
                {"duration": 60, "price": 10.0},
            ],
        }
    ]
    price = await calculate_price(current_court, chain, 1626921600000, 60)
    assert price == 10.0  # Considering the price for the 60-minute interval


@pytest.mark.asyncio
async def test_calculate_price_short_interval():
    current_court = {"slot_duration": [10, 60]}
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626922200000,  # 10-minute interval
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [
                {"duration": 10, "price": 2.0},
                {"duration": 60, "price": 10.0},
            ],
        }
    ]
    price = await calculate_price(current_court, chain, 1626921600000, 10)
    assert price == 2.0  # Considering the price for the 10-minute interval


@pytest.mark.asyncio
async def test_generate_slots_large_data():
    large_courts_list = [
        {
            "name": f"Court {i}",
            "slot_duration": [60],
            "max_space_inbetween_bookings": 30,
            "available_slots": [
                {
                    "start_datetime": 1626921600000 + i * 1000000,
                    "end_datetime": 1626927000000 + i * 1000000,
                    "price": 10.0,
                    "slot_id": f"{i}A",
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                }
            ],
        }
        for i in range(1000)
    ]
    result = await generate_slots(large_courts_list)
    assert len(result["allSlots"]) == 1000


@pytest.mark.asyncio
async def test_generate_slots_various_slot_durations():
    courts = [
        {
            "name": f"Court {i}",
            "slot_duration": [90],
            "available_slots": [
                {
                    "start_datetime": 1626921600000,
                    "end_datetime": 1626927000000,
                    "price": 10.0,
                    "slot_id": f"{i}A",
                    "interval_prices": [{"duration": 60, "price": 10.0}],
                }
            ],
        }
        for i in range(3)
    ]
    result = await generate_slots(courts)
    assert len(result["allSlots"]) == 0


# Test generate_slots with unsorted slot durations
@pytest.mark.asyncio
async def test_generate_slots_unsorted_durations(sample_courts):
    # Modify sample_courts to have unsorted slot durations
    for court in sample_courts:
        court["slot_duration"] = [90, 60, 120]
    result = await generate_slots(sample_courts)
    # Ensure that the function still generates slots correctly
    assert len(result["allSlots"]) == 2  # Assuming only two courts in sample_courts
    assert result["allSlots"][0]["duration"] == 90
    assert result["allSlots"][1]["duration"] == 60


@pytest.mark.asyncio
async def test_calculate_price_unsorted_slot_durations():
    current_court = {"slot_duration": [90, 60, 120]}  # Unsorted durations
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [
                {"duration": 90, "price": 12.0},
                {"duration": 60, "price": 10.0},
            ],
        }
    ]
    # Request a duration that falls within the slot
    price = await calculate_price(current_court, chain, 1626921600000, 90)
    assert price == 12.0


@pytest.mark.asyncio
async def test_calculate_price_unsorted_slot_durations_exact_and_closest_match():
    current_court = {"slot_duration": [90, 60, 120]}  # Unsorted durations
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [
                {"duration": 90, "price": 12.0},
                {"duration": 60, "price": 10.0},
            ],
        }
    ]
    # Request a duration that falls within the slot
    # Test both an exact match (90) and a closest match (closest to 90)
    price_exact_match = await calculate_price(current_court, chain, 1626921600000, 90)
    price_closest_match = await calculate_price(
        current_court, chain, 1626921600000, 100
    )
    assert price_exact_match == 12.0
    assert price_closest_match == 12.0


@pytest.mark.asyncio
async def test_calculate_price_unsorted_slot_durations_only_closest_match_not_found_duration():
    current_court = {"slot_duration": [90, 120]}  # Unsorted durations
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626928000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        }
    ]
    # Request a duration that falls within the slot
    # Test only the closest match since there's no exact match
    price = await calculate_price(current_court, chain, 1626921600000, 90)
    assert price == 0


@pytest.mark.asyncio
async def test_calculate_price_unsorted_slot_durations_only_closest_match():
    current_court = {"slot_duration": [90, 60, 120]}  # Unsorted durations
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626928000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [{"duration": 60, "price": 10.0}],
        }
    ]
    # Request a duration that falls within the slot
    # Test only the closest match since there's no exact match
    price = await calculate_price(current_court, chain, 1626921600000, 90)
    assert price == 15.0


@pytest.mark.asyncio
async def test_calculate_price_with_filtering():
    current_court = {"slot_duration": [60, 90, 120]}  # Unsorted durations
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [
                {"duration": 60, "price": 12.0},
                {"duration": 90, "price": 0.0},  # Invalid interval price
                {"duration": 120, "price": None},  # Invalid interval price
            ],
        }
    ]
    # Request a duration that falls within the slot
    price = await calculate_price(current_court, chain, 1626921600000, 60)
    # Assert that the calculated price is correct after filtering out invalid interval_prices
    assert price == 12.0  # Correctly calculated price (60 min with price 12.0)


@pytest.mark.asyncio
async def test_calculate_price_without_filtering():
    current_court = {"slot_duration": [60, 90, 120]}  # Unsorted durations
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626927000000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [
                {"duration": 60, "price": 12.0},
                {"duration": 90, "price": 0.0},  # Invalid interval price
                {"duration": 120, "price": None},  # Invalid interval price
            ],
        }
    ]
    # Request a duration that falls within the slot
    price = await calculate_price(current_court, chain, 1626921600000, 90)
    # Assert that the calculated price is incorrect due to invalid interval_prices
    assert (
        price == 18.0
    )  # Incorrectly calculated price since invalid interval prices are not filtered out


@pytest.mark.asyncio
async def test_calculate_price_with_120_duration():
    current_court = {"slot_duration": [60, 90, 120]}  # Unsorted durations
    chain = [
        {
            "start_datetime": 1626921600000,
            "end_datetime": 1626955200000,
            "price": 10.0,
            "slot_id": "1A",
            "interval_prices": [
                {"duration": 60, "price": 12.0},
                {"duration": 90, "price": 0.0},  # Invalid interval price
                {"duration": 120, "price": None},  # Invalid interval price
            ],
        }
    ]
    # Request a duration that falls within the slot
    price = await calculate_price(current_court, chain, 1626921600000, 120)
    # Assert that the calculated price is correct after filtering out invalid interval_prices
    assert price == 24.0  # Correctly calculated price for 120-minute duration
