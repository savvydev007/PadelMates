from typing import Any, Dict, List, Optional, Union

from bson import ObjectId

import database
import internal
import utils
from CONSTANTS import DEFAULT_LEVEL_SYSTEM
from database import (
    get_activity_join_participants_db,
    get_activity_join_request_list_db,
    get_activity_join_waiting_list_db,
    get_activity_record_court_ids_db,
    get_activity_record_court_player_ids_db,
    get_activity_record_with_court_and_type,
    get_available_credit_info_of_players,
    get_participant_infos_db,
    get_players_level_assessment_db,
    get_players_levels_db,
)
from log import logger


async def get_lock_slot_info(
    lock_slot_ids: List[str],
):
    """Get lock slot template

    Args:
        lock_slot_ids (List[str]): list of lock slot ids

    Returns:
        List[Dict[str, Any]]: list of lock slot template
    """

    return {
        lock_slot_id: {
            "player_id": lock_slot_id,
            "name": f"{lock_slot_id[18:]}",  # __lock_slot__001__Gonzalo
            "photo_url": "",
        }
        for lock_slot_id in lock_slot_ids
    }


async def get_not_found_player_info(
    not_found_player_ids: List[str],
):
    """Get not found player template

    Args:
        not_found_player_ids (List[str]): list of not found player ids

    Returns:
        List[Dict[str, Any]]: list of not found player template
    """

    return {
        not_found_player_id: {
            "player_id": not_found_player_id,
            "name": "USER_DOES_NOT_EXIST",
            "photo_url": "",
        }
        for not_found_player_id in not_found_player_ids
    }


async def get_activity_participants(  # noqa: C901
    activity_record_id: str,
):
    """Get activity participants

    Args:
        activity_record_id (str): activity record id

    Returns:
        List[Dict[str, Any]]: list of activity participants
    """
    try:
        activity_record_doc = await database.get_activity_record_info_db(
            activity_record_id
        )
        assert activity_record_doc, "activity record not found"
        activity_type = activity_record_doc.get("activity_type")
        club_id = activity_record_doc.get("club_id")
        activity_doc = await database.get_activity_info_db(
            activity_record_doc.get("activity_id"),
            activity_record_doc.get("activity_type"),
        )
        category = activity_doc.get("category")

        if activity_type == "Book Court" and category in [
            "series game ordinary",
            "series game extra",
        ]:
            series_match = await internal.get_series_match_by_activity_id(
                activity_record_id
            )
            if series_match:
                participant_info_list = []
                teams = series_match.get("teams")
                for team in teams:
                    players = team.get("players")
                    for player in players:
                        participant_info_list.append(
                            {
                                "type": "SERIES_GAMES",
                                "player_info": [
                                    {
                                        "team_id": team.get("teamId"),
                                        "team_name": team.get("teamName"),
                                        "player_id": player.get("playerId"),
                                        "name": player.get("name"),
                                        "photo_url": player.get("profilePic"),
                                    }
                                ],
                            }
                        )
                return participant_info_list
            else:
                return []
        # get players in activity_record
        player_ids: List = []
        player_id_dict: Dict[str, Any] = (
            await get_activity_record_court_player_ids_db(
                activity_record_id=activity_record_id
            )
            or {}
        )

        assert player_id_dict, "activity record not found"

        if not player_id_dict or not player_id_dict.get("players"):
            return []

        assert player_id_dict.get("court_ids"), "No court ids found in activity record"

        court_ids_list: List[str] = player_id_dict.get("court_ids", [])
        court_ids = [ObjectId(court_id) for court_id in court_ids_list]

        court_game_types = await database.get_court_sport_types_db(court_ids=court_ids)
        if not court_game_types:
            utils.raise_exception(
                message="No court game types found for the given court ids",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        sport_type = court_game_types[0]["sport_type"]
        if not sport_type:
            utils.raise_exception(
                message="No valid sport type found",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        player_ids = player_id_dict.get("players", [])
        is_team = player_id_dict.get("players_type") == "array"
        if is_team:
            player_ids = [
                player_id for player_ids in player_ids for player_id in player_ids
            ]

    except Exception as e:
        utils.raise_exception(e=e)

    parent_id = await internal.get_credit_hierachy_club_ids(player_id_dict["club_id"])
    player_credit_info = await get_available_credit_info_of_players(
        club_id, player_ids, parent_id
    )

    activity_joins = await get_activity_join_participants_db(
        activity_record_id=activity_record_id,
        player_ids=player_ids,
    )

    player_infos = await get_participant_infos_db(
        player_ids=player_ids,
    )

    try:
        assert activity_joins, "No activity joins found to get participants"
        assert sport_type, "No court game types found to get levels"

        player_id_to_info = {
            player_info["player_id"]: player_info for player_info in player_infos
        }
        levels = []
        level_assessments = []

        for i, activity_join in enumerate(activity_joins):
            if player_id_to_info.get(activity_join["player_ids"][0]):
                activity_joins[i]["player_ids"][0] = player_id_to_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and player_id_to_info.get(activity_join["player_ids"][1]):
                activity_joins[i]["player_ids"][1] = player_id_to_info.get(
                    activity_join["player_ids"][1]
                )

    except Exception as e:
        utils.raise_exception(e=e)

    if sport_type:
        user_ids = [player_info["user_id"] for player_info in player_infos]
        levels = await get_players_levels_db(
            game_type=sport_type,
            user_ids=user_ids,
        )

        player_emails = [player_info["email"] for player_info in player_infos]
        level_assessments = await get_players_level_assessment_db(
            game_type=sport_type,
            player_emails=player_emails,
        )

    try:
        level_dict = {}
        level_assessment_dict = {}

        if not sport_type and not levels:
            utils.raise_non_http_exception(message="level system is not found")
        else:
            level_dict = {level["userId"]: level["level"] for level in levels}

        if sport_type and level_assessments:
            level_assessment_dict = {
                level_assessment["playerEmail"]: level_assessment["avg_level_assess"]
                for level_assessment in level_assessments
            }

        for i, activity_join in enumerate(activity_joins):
            if isinstance(activity_join["player_ids"][0], dict):
                activity_joins[i]["player_ids"][0]["level"] = level_dict.get(
                    activity_join["player_ids"][0]["user_id"]
                )
                activity_joins[i]["player_ids"][0][
                    "level_assessment"
                ] = level_assessment_dict.get(activity_join["player_ids"][0]["email"])

            if is_team and isinstance(activity_join["player_ids"][1], dict):
                activity_joins[i]["player_ids"][1]["level"] = level_dict.get(
                    activity_join["player_ids"][1]["user_id"]
                )
                activity_joins[i]["player_ids"][1][
                    "level_assessment"
                ] = level_assessment_dict.get(activity_join["player_ids"][1]["email"])

        found_player_ids = (
            [player_info["player_id"] for player_info in player_infos]
            if player_infos
            else []
        )
        lock_slots = [
            player_id
            for player_id in player_ids
            if player_id.startswith("__lock_slot__")
        ]
        not_found_player_ids = [
            player_id
            for player_id in player_ids
            if player_id not in found_player_ids and player_id not in lock_slots
        ]

        lock_slot_info = await get_lock_slot_info(lock_slot_ids=lock_slots)
        not_found_player_info = await get_not_found_player_info(
            not_found_player_ids=not_found_player_ids
        )

        for i, activity_join in enumerate(activity_joins):
            if activity_join["player_ids"][0] in lock_slots:
                activity_joins[i]["player_ids"][0] = lock_slot_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and activity_join["player_ids"][1] in lock_slots:
                activity_joins[i]["player_ids"][1] = lock_slot_info.get(
                    activity_join["player_ids"][1]
                )

            if activity_join["player_ids"][0] in not_found_player_ids:
                activity_joins[i]["player_ids"][0] = not_found_player_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and activity_join["player_ids"][1] in not_found_player_ids:
                activity_joins[i]["player_ids"][1] = not_found_player_info.get(
                    activity_join["player_ids"][1]
                )
            for player_id_info in activity_join["player_ids"]:
                if isinstance(player_id_info, dict):
                    transaction = await database.get_transaction_info_by_source_id(
                        activity_record_id,
                        player_id_info.get("user_id", ""),
                        "PAYMENT_SUCCESS",
                    )
                    if transaction:
                        activity_join["online_receipt_url"] = transaction.get(
                            "receiptUrl"
                        )

            if activity_join.get("join_request") not in [
                "PENDING",
                "ACCEPTED",
                "REJECTED",
            ]:
                activity_joins[i]["join_request"] = "ACCEPTED"
            activity_joins[i]["player_info"] = activity_join.pop("player_ids")

            for player in activity_joins[i]["player_info"]:
                player["credit_info"] = player_credit_info.get(player["player_id"], [])
                player["credit"] = await internal.get_available_credits_of_players(
                    player["credit_info"]
                )
                player_id = player.get("player_id", "")
                if not player_id.startswith("__lock_slot"):
                    if player.get("level") is None or player["level"] == "none":
                        if (
                            player.get("level_assessment") is not None
                            and player["level_assessment"] != "none"
                        ):
                            player["level"] = player["level_assessment"]
                        else:
                            player["level"] = 1
                else:
                    print(f"Skipping player with invalid player_id: {player_id}")

                result = await internal.get_club_info_detail_response(club_id)
                sport_type = str(sport_type).upper()
                if player.get("level"):
                    matching_system = next(
                        (
                            item["system"]
                            for item in result.get("levelSystem", [])
                            if item["sportType"] == sport_type
                        ),
                        None,
                    )
                    if matching_system:
                        updated_level = await database.convert_player_level(
                            player["level"],
                            sport_type,
                            current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                            target_system=matching_system,
                        )
                        player["level"] = updated_level
                    else:
                        logger.warning(
                            f"No matching system found for sport type: {sport_type}"
                        )
                else:
                    logger.warning(
                        f"Player {player_id} has invalid or missing level information"
                    )

            activity_joins[i]["removed"] = activity_join.get("removed")

        return activity_joins

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_request_list(  # noqa: C901
    activity_record_id: str,
):
    """Get activity request list

    Args:
        activity_record_id (str): activity record id

    Returns:
        List[Dict[str, Any]]: list of activity request list
    """

    # check if activity is team or single
    # get activity joins where join_request is PENDING
    # get player details from player_ids
    # get court ids from activity record
    # get game types from court ids
    # get levels from player_ids
    # get level assessments from player_ids

    activity_record_doc = await get_activity_record_with_court_and_type(
        activity_record_id=activity_record_id
    )
    logger.info(activity_record_doc)

    try:
        assert activity_record_doc is not None, "Could not find activity record."
        activity_record_dict: Dict[str, Any] = dict(activity_record_doc)

        assert activity_record_dict.get(
            "court_ids"
        ), "No court ids found in activity record"

        court_ids_list: List[str] = activity_record_dict.get("court_ids", [])
        court_ids = [ObjectId(court_id) for court_id in court_ids_list]

        is_team = str(activity_record_dict.get("tournament_type", "")).startswith(
            "Team"
        )
        logger.info(is_team)

    except Exception as e:
        utils.raise_exception(e=e)

    activity_joins = await get_activity_join_request_list_db(
        activity_record_id=activity_record_id, is_team=is_team
    )
    if not activity_joins:
        return []

    try:
        player_ids = []
        for activity_join in activity_joins:
            player_ids.extend(activity_join["player_ids"])

        court_game_types = await database.get_court_sport_types_db(court_ids=court_ids)
        sport_type = court_game_types[0]["sport_type"]
        player_infos = await get_participant_infos_db(
            player_ids=player_ids,
        )
        assert sport_type, "No court game types found to get levels"

        player_id_to_info = {
            player_info["player_id"]: player_info for player_info in player_infos
        }

        levels = []
        level_assessments = []

        for i, activity_join in enumerate(activity_joins):
            if player_id_to_info.get(activity_join["player_ids"][0]):
                activity_joins[i]["player_ids"][0] = player_id_to_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and player_id_to_info.get(activity_join["player_ids"][1]):
                activity_joins[i]["player_ids"][1] = player_id_to_info.get(
                    activity_join["player_ids"][1]
                )

    except Exception as e:
        utils.raise_exception(e=e)

    if sport_type:
        user_ids = [player_info["user_id"] for player_info in player_infos]
        levels = await get_players_levels_db(
            game_type=sport_type,
            user_ids=user_ids,
        )

        player_emails = [player_info["email"] for player_info in player_infos]
        level_assessments = await get_players_level_assessment_db(
            game_type=sport_type,
            player_emails=player_emails,
        )

    try:

        level_dict = {}
        level_assessment_dict = {}

        if sport_type and levels:
            level_dict = {level["userId"]: level["level"] for level in levels}

        if sport_type and level_assessments:
            level_assessment_dict = {
                level_assessment["playerEmail"]: level_assessment["avg_level_assess"]
                for level_assessment in level_assessments
            }

        for i, activity_join in enumerate(activity_joins):
            if isinstance(activity_join["player_ids"][0], dict):
                activity_joins[i]["player_ids"][0]["level"] = level_dict.get(
                    activity_join["player_ids"][0]["user_id"]
                )
                activity_joins[i]["player_ids"][0][
                    "level_assessment"
                ] = level_assessment_dict.get(activity_join["player_ids"][0]["email"])

            if is_team and isinstance(activity_join["player_ids"][1], dict):
                activity_joins[i]["player_ids"][1]["level"] = level_dict.get(
                    activity_join["player_ids"][1]["user_id"]
                )
                activity_joins[i]["player_ids"][1][
                    "level_assessment"
                ] = level_assessment_dict.get(activity_join["player_ids"][1]["email"])

        found_player_ids = (
            [player_info["player_id"] for player_info in player_infos]
            if player_infos
            else []
        )
        lock_slots = [
            player_id
            for player_id in player_ids
            if player_id.startswith("__lock_slot__")
        ]
        not_found_player_ids = [
            player_id
            for player_id in player_ids
            if player_id not in found_player_ids and player_id not in lock_slots
        ]

        lock_slot_info = await get_lock_slot_info(lock_slot_ids=lock_slots)
        not_found_player_info = await get_not_found_player_info(
            not_found_player_ids=not_found_player_ids
        )

        for i, activity_join in enumerate(activity_joins):
            if activity_join["player_ids"][0] in lock_slots:
                activity_joins[i]["player_ids"][0] = lock_slot_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and activity_join["player_ids"][1] in lock_slots:
                activity_joins[i]["player_ids"][1] = lock_slot_info.get(
                    activity_join["player_ids"][1]
                )

            if activity_join["player_ids"][0] in not_found_player_ids:
                activity_joins[i]["player_ids"][0] = not_found_player_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and activity_join["player_ids"][1] in not_found_player_ids:
                activity_joins[i]["player_ids"][1] = not_found_player_info.get(
                    activity_join["player_ids"][1]
                )

            # if activity_join.get("join_request") not in [
            #     "PENDING",
            #     "ACCEPTED",
            #     "REJECTED",
            # ]:
            #     activity_joins[i]["join_request"] = "ACCEPTED"

            activity_joins[i]["player_info"] = activity_join.pop("player_ids")
        club_info = await database.get_activity_record_info_db(activity_record_id)
        club_id = club_info.get("club_id")

        # if level is missing assign it assessment level if exists else assign it 1
        for i, activity_join in enumerate(activity_joins):
            for player in activity_join["player_info"]:
                if not player["player_id"].startswith("__lock_slot__"):
                    if not player.get(
                        "level"
                    ):  # If player["level"] is None or not present
                        if "level_assessment" in activity_joins[i]:
                            player["level"] = activity_joins[i]["level_assessment"]
                        else:
                            player[
                                "level"
                            ] = 1  # Set to the lowest value if no level assessment is set

        result = await internal.get_club_info_detail_response(club_id)
        sport_type = str(sport_type).upper()
        if sport_type:
            matching_system = next(
                (
                    item["system"]
                    for item in result.get("levelSystem", [])
                    if item["sportType"] == sport_type
                ),
                None,
            )

        if matching_system:
            for player in activity_joins[i]["player_info"]:
                if (
                    not player["player_id"].startswith("__lock_slot__")
                    and "level" in player
                ):
                    updated_level = await database.convert_player_level(
                        player["level"],
                        sport_type,
                        current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                        target_system=matching_system,
                    )
                    player["level"] = updated_level
        else:
            logger.warning(f"No matching system found for sport type: {sport_type}")

        return activity_joins

    except Exception as e:
        utils.raise_exception(e=e)


async def get_activity_waiting_list(  # noqa: C901
    activity_record_id: str,
):
    """Get activity waiting list

    Args:
        activity_record_id (str): activity record id

    Returns:
        List[Dict[str, Any]]: list of activity waiting list
    """

    # get activity joins where waiting is True
    # get player details from player_ids
    # get court ids from activity record
    # get game types from court ids
    # get levels from player_ids
    # get level assessments from player_ids

    court_ids_doc: Dict[str, Any] = dict(
        await get_activity_record_court_ids_db(activity_record_id=activity_record_id)
    )

    activity_joins = await get_activity_join_waiting_list_db(
        activity_record_id=activity_record_id,
    )
    try:
        assert court_ids_doc.get("court_ids"), "No court ids found in activity record"
        if not activity_joins:
            return []

        court_ids_list: List[str] = court_ids_doc.get("court_ids", [])
        court_ids = [ObjectId(court_id) for court_id in court_ids_list]

        is_team = len(activity_joins[0].get("player_ids", [])) == 2
        player_ids = []
        for activity_join in activity_joins:
            player_ids.extend(activity_join["player_ids"])

    except Exception as e:
        utils.raise_exception(e=e)

    court_game_types = await database.get_court_sport_types_db(court_ids=court_ids)
    sport_type = court_game_types[0]["sport_type"]
    player_infos = await get_participant_infos_db(
        player_ids=player_ids,
    )
    try:
        assert sport_type, "No court game types found to get levels"

        player_id_to_info = {
            player_info["player_id"]: player_info for player_info in player_infos
        }

        levels = []
        level_assessments = []

        for i, activity_join in enumerate(activity_joins):
            if player_id_to_info.get(activity_join["player_ids"][0]):
                activity_joins[i]["player_ids"][0] = player_id_to_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and player_id_to_info.get(activity_join["player_ids"][1]):
                activity_joins[i]["player_ids"][1] = player_id_to_info.get(
                    activity_join["player_ids"][1]
                )

    except Exception as e:
        utils.raise_exception(e=e)

    if sport_type:

        user_ids = [player_info["user_id"] for player_info in player_infos]
        levels = await get_players_levels_db(
            game_type=sport_type,
            user_ids=user_ids,
        )

        player_emails = [player_info["email"] for player_info in player_infos]
        level_assessments = await get_players_level_assessment_db(
            game_type=sport_type,
            player_emails=player_emails,
        )

    try:

        level_dict = {}
        level_assessment_dict = {}

        if sport_type and levels:
            level_dict = {level["userId"]: level["level"] for level in levels}

        if sport_type and level_assessments:
            level_assessment_dict = {
                level_assessment["playerEmail"]: level_assessment["avg_level_assess"]
                for level_assessment in level_assessments
            }

        for i, activity_join in enumerate(activity_joins):
            if isinstance(activity_join["player_ids"][0], dict):
                activity_joins[i]["player_ids"][0]["level"] = level_dict.get(
                    activity_join["player_ids"][0]["user_id"]
                )
                activity_joins[i]["player_ids"][0][
                    "level_assessment"
                ] = level_assessment_dict.get(activity_join["player_ids"][0]["email"])

            if is_team and isinstance(activity_join["player_ids"][1], dict):
                activity_joins[i]["player_ids"][1]["level"] = level_dict.get(
                    activity_join["player_ids"][1]["user_id"]
                )
                activity_joins[i]["player_ids"][1][
                    "level_assessment"
                ] = level_assessment_dict.get(activity_join["player_ids"][1]["email"])

        found_player_ids = (
            [player_info["player_id"] for player_info in player_infos]
            if player_infos
            else []
        )
        lock_slots = [
            player_id
            for player_id in player_ids
            if player_id.startswith("__lock_slot__")
        ]
        not_found_player_ids = [
            player_id
            for player_id in player_ids
            if player_id not in found_player_ids and player_id not in lock_slots
        ]

        lock_slot_info = await get_lock_slot_info(lock_slot_ids=lock_slots)
        not_found_player_info = await get_not_found_player_info(
            not_found_player_ids=not_found_player_ids
        )

        for i, activity_join in enumerate(activity_joins):
            if activity_join["player_ids"][0] in lock_slots:
                activity_joins[i]["player_ids"][0] = lock_slot_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and activity_join["player_ids"][1] in lock_slots:
                activity_joins[i]["player_ids"][1] = lock_slot_info.get(
                    activity_join["player_ids"][1]
                )

            if activity_join["player_ids"][0] in not_found_player_ids:
                activity_joins[i]["player_ids"][0] = not_found_player_info.get(
                    activity_join["player_ids"][0]
                )
            if is_team and activity_join["player_ids"][1] in not_found_player_ids:
                activity_joins[i]["player_ids"][1] = not_found_player_info.get(
                    activity_join["player_ids"][1]
                )

            # if activity_join.get("join_request") not in [
            #     "PENDING",
            #     "ACCEPTED",
            #     "REJECTED",
            # ]:
            #     activity_joins[i]["join_request"] = "ACCEPTED"

            activity_joins[i]["player_info"] = activity_join.pop("player_ids")

        club_info = await database.get_activity_record_info_db(activity_record_id)
        club_id = club_info.get("club_id")

        # if level is missing assign it assessment level if exists else assign it 1
        for i, activity_join in enumerate(activity_joins):
            for player in activity_join["player_info"]:
                if not player["player_id"].startswith("__lock_slot__"):
                    if not player.get(
                        "level"
                    ):  # If player["level"] is None or not present
                        if "level_assessment" in activity_joins[i]:
                            player["level"] = activity_joins[i]["level_assessment"]
                        else:
                            player[
                                "level"
                            ] = 1  # Set to the lowest value if no level assessment is set

        result = await internal.get_club_info_detail_response(club_id)
        sport_type = str(sport_type).upper()
        if sport_type:
            matching_system = next(
                (
                    item["system"]
                    for item in result.get("levelSystem", [])
                    if item["sportType"] == sport_type
                ),
                None,
            )
        if matching_system:
            for player in activity_joins[i]["player_info"]:
                if (
                    not player["player_id"].startswith("__lock_slot__")
                    and "level" in player
                ):
                    updated_level = await database.convert_player_level(
                        player["level"],
                        sport_type,
                        current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                        target_system=matching_system,
                    )
                    player["level"] = updated_level
        return activity_joins

    except Exception as e:
        utils.raise_exception(e=e)
