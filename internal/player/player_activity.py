from itertools import chain
from typing import Any, Dict, List, Optional, Union

from bson.objectid import ObjectId

import database
import internal
import utils
from CONSTANTS import (
    ACTIVITY_INTERVAL,
    ACTIVITY_TYPE,
    COLLECTION_ACTIVITY_TYPE,
    CollInfo,
    DBInfo,
)
from database import mongodb_client


async def format_players_info(player_id: str, activity_record_id: str):
    """Format the players info

    Args:
        player_id (str): player id
        activity_record_id (str): activity record id

    Returns:
        Dict: player info
    """

    player = await database.get_player_user_full_info(player_id)
    if not player:
        return None
    player["_id"] = str(player["_id"])

    ## After merging users with players collection
    # game_interest = mongodb_client[DBInfo.database][CollInfo.gameinterests].find_one(
    #     {
    #         "userId": player_id,
    #         "gameType": "padel", ## gameType should be added in activity_records or somewhere else
    #     }
    # )

    joint_activity = mongodb_client[DBInfo.database][CollInfo.activity_joins].find_one(
        {
            "activity": "Match",
            "activity_record_id": activity_record_id,
            "player_ids": [player_id],
        }
    )

    if joint_activity and joint_activity.get("position"):
        player["position"] = joint_activity["position"]
    else:
        player["position"] = None

    return {
        "player_id": player["_id"],
        "player_name": player["name"],
        "photo_url": player.get("photo_url"),
        # "level": game_interest["level"], #after merging
        "pro": player.get("pro"),
        "position": player["position"],
    }


async def get_multiple_booking_info_db(
    activity_ids: List[Union[ObjectId, str]],
    activity_type: Optional[ACTIVITY_TYPE],
    is_club: bool = True,
):
    """
    Get multiple booking info from the database

    Args:
        activity_ids (List[ObjectId]): list of activity ids
        activity_type (Optional[ACTIVITY_TYPE]): activity type
        is_club: bool - To control what players can see vs the club

    Returns:
        booking_info (List[Dict]): list of booking info
    """

    try:
        activity_ids = [ObjectId(activity_id) for activity_id in activity_ids]

        # get all booking info of a particular activity type
        if activity_type:
            query: Dict[str, Any] = {
                "_id": {"$in": activity_ids},
            }
            if not is_club and activity_type == "Match":
                query["match_type"] = "Public"

            activities = list(
                mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE[activity_type]
                ].find(query)
            )

        else:
            # get all booking info of matches
            matches = list(
                mongodb_client[DBInfo.database][COLLECTION_ACTIVITY_TYPE["Match"]].find(
                    {
                        "_id": {"$in": activity_ids},
                        "match_type": "Public",
                    }
                )
            )

            # get all booking info of tournaments
            tournaments = list(
                mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE["Tournament"]
                ].find(
                    {
                        "_id": {"$in": activity_ids},
                    }
                )
            )

            # get all booking info of trainings
            trainings = list(
                mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE["Training"]
                ].find(
                    {
                        "_id": {"$in": activity_ids},
                    }
                )
            )

            activities = matches + tournaments + trainings

        activity_ids = [str(activity["_id"]) for activity in activities]
        activity_records_from_activity_ids = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {"activity_id": {"$in": activity_ids}}
            )
        )

        activity_records_courts_ids = [
            record["court_ids"] for record in activity_records_from_activity_ids
        ]
        flattened_activity_records_courts_ids_list = list(
            chain(*activity_records_courts_ids)
        )
        courts_map = {
            str(court["_id"]): court["name"]
            for court in await internal.get_a_court_from_ids_db(
                flattened_activity_records_courts_ids_list
            )
        }

        activity_record_map = {
            record["activity_id"]: record
            for record in activity_records_from_activity_ids
        }

        # modify each activity to have all the required fields
        for activity in activities:
            activity["_id"] = str(activity["_id"])
            activity_record = activity_record_map.get(activity["_id"])

            # set activity record id of activity
            if activity_record:
                activity["activity_record_id"] = str(activity_record["_id"])

            # get current_no_of_players
            if activity_record and activity_record.get("players"):
                activity["current_no_of_players"] = (
                    sum(len(team) for team in activity_record["players"])
                    if isinstance(activity_record["players"][0], list)
                    else len(activity_record["players"])
                )
            else:
                activity["current_no_of_players"] = 0

            # get the players info of the activity
            if activity_record and activity_record.get("players"):
                players = []
                for player_id in activity_record["players"]:
                    if isinstance(player_id, list):
                        team_players = []
                        for player in player_id:
                            my_player = await format_players_info(
                                player, str(activity_record["_id"])
                            )
                            if my_player:
                                team_players.append(my_player)
                        players.extend(team_players)
                    else:
                        my_player = await format_players_info(
                            player_id, str(activity_record["_id"])
                        )
                        if my_player:
                            players.append(my_player)

                # only show the first 4 players
                activity["players"] = players if len(players) <= 4 else players[:4]

            # get the court info of the activity
            if activity_record and activity_record.get("court_ids"):
                courts = []
                for court_id in activity_record["court_ids"]:
                    my_court = {
                        "court_id": court_id,
                        "court_name": courts_map.get(court_id),
                    }
                    courts.append(my_court)

                activity["court_info"] = courts

            activity["is_booked"] = True

        return activities

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_activities_of_a_club_from_db(
    club_id: str, activity_type: Optional[ACTIVITY_TYPE], limit: int, skip: int
):
    # sourcery skip: inline-immediately-returned-variable
    """
    Get all activities of a club from the database

    Args:
        club_id (str): club id
        activity_type (Optional[ACTIVITY_TYPE]): activity type
        limit (int): limit
        skip (int): skip

    Returns:
        all_booking_infos (List[Dict]): list of all booking infos
    """

    current_time_in_ms = await utils.current_utc_timestamp_in_milliseconds()

    try:
        # get all ongoing and future activity records of a particular activity type of a club
        if activity_type:
            all_activity_records = list(
                mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                    {
                        "end_datetime": {"$gte": current_time_in_ms},
                        "club_id": club_id,
                        "activity_type": activity_type,
                    },
                    limit=limit,
                    skip=skip,
                )
            )

        # get all ongoing and future activity records of a club
        else:
            all_activity_records = list(
                mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                    {
                        "end_datetime": {"$gte": current_time_in_ms},
                        "club_id": club_id,
                        "activity_type": {"$ne": "Book Court"},
                    },
                    limit=limit,
                    skip=skip,
                )
            )

        # print(f"\n\nall_activity_records: {len(all_activity_records)}")
        # print(f"\n\nall_activity_records: {all_activity_records}\n\n")

    except Exception as e:
        utils.raise_exception(e=e)

    if not all_activity_records:
        utils.raise_exception(
            message="No activity records found for the current time",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # for activity_record in all_activity_records:
    #     activity_record["_id"] = str(activity_record["_id"])

    all_activity_ids = [
        activity_record["activity_id"] for activity_record in all_activity_records
    ]

    # get all booking infos of all activities
    all_booking_infos = await get_multiple_booking_info_db(
        all_activity_ids, activity_type, is_club=False
    )

    return all_booking_infos


async def get_user_activity_history(
    club_id: str,
    interval: ACTIVITY_INTERVAL,
    player_id: Optional[str],
    guest_name: Optional[str],
    limit: int = 0,
    skip: int = 0,
):
    """Get Past, Present and Future activity of a player giver player_id or username

    Args:
        club_id: str
        player_id: Optional[str] FirebaseUID
        user_name: Optional[str]
        interval: ACTIVITY_INTERVAL

    Returns:
        Activity Info - title, time, price, level

    """
    try:
        activity_types = ["Book Court", "Match", "Tournament", "Training"]
        assert player_id or guest_name, "Both player_id and guest_name can't be empty."
        assert not (
            player_id and guest_name
        ), "Both player_id and guest_name can't be present."

        player_activities = []
        if player_id:
            player_activity_docs = await database.search_activity_of_players(
                club_id, [player_id], interval, activity_types, limit, skip
            )
        elif guest_name:
            activity_record_ids = await database.get_guest_activities_db(
                club_id, guest_name
            )
            player_activity_docs = await database.search_activity_of_guest_players(
                activity_record_ids, interval, activity_types, limit, skip
            )
        else:
            return []

        if not player_activity_docs:
            return []

        activity_ids = [item["activity_id"] for item in player_activity_docs]

        join_docs = (
            await database.get_activity_join_price_given_id(activity_ids, [player_id])
            if player_id is not None
            else await database.get_activity_join_price_given_name(
                activity_ids, f"^__lock_slot__[0-9]*__*{guest_name}$"
            )
        )

        amount_dict = {item["activity_id"]: item["amount"] for item in join_docs}
        for item in activity_types:
            activity_info = list(
                mongodb_client[DBInfo.database][COLLECTION_ACTIVITY_TYPE[item]].find(
                    {
                        "_id": {
                            "$in": [
                                ObjectId(activity_id) for activity_id in activity_ids
                            ]
                        }
                    },
                    {
                        "_id": 0,
                        "activity_id": {"$toString": "$_id"},
                        "activity_type": "$activity",
                        "title": 1,
                        "start_datetime": 1,
                        "stop_datetime": 1,
                        "min_level": 1,
                        "max_level": 1,
                    },
                )
            )

            for item in activity_info:
                item["paid_amount"] = amount_dict.get(item["activity_id"], 0)  # type: ignore
            player_activities.extend(activity_info)
        if interval == "PAST":
            return sorted(
                player_activities, key=lambda item: item["start_datetime"], reverse=True  # type: ignore
            )
        else:
            return sorted(
                player_activities, key=lambda item: item["start_datetime"]  # type: ignore
            )
    except Exception as e:
        utils.raise_exception(e=e)
    return "Working"
