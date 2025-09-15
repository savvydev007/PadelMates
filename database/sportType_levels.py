from bson import ObjectId

import database
import internal
import utils
from CONSTANTS import DEFAULT_LEVEL_SYSTEM, CollInfo, DBInfo
from log import logger

from .mongo_connect import mongodb_client


async def convert_player_level(
    level: float, sport_type: str, current_system: str, target_system: str
):

    try:
        pipeline = [
            {"$match": {"sportType": sport_type}},
            {
                "$facet": {
                    "currentLevels": [
                        {"$match": {"system": current_system}},
                        {"$unwind": "$levels"},
                        {"$group": {"_id": None, "levels": {"$push": "$levels.level"}}},
                        {"$project": {"_id": 0, "levels": 1}},
                    ],
                    "targetLevels": [
                        {"$match": {"system": target_system}},
                        {"$unwind": "$levels"},
                        {"$group": {"_id": None, "levels": {"$push": "$levels.level"}}},
                        {"$project": {"_id": 0, "levels": 1}},
                    ],
                }
            },
        ]

        # Execute the aggregation pipeline
        result = list(mongodb_client[DBInfo.database][CollInfo.sport_type_levels].aggregate(pipeline))  # type: ignore

        # Extract the levels lists from the result
        current_result = result[0]["currentLevels"]
        target_result = result[0]["targetLevels"]

        current_level_list = (
            [level for res in current_result for level in res["levels"]]
            if current_result
            else []
        )

        target_level_list = (
            [level for res in target_result for level in res["levels"]]
            if target_result
            else []
        )

        if current_level_list == [] or target_level_list == []:
            logger.warning("Data not found for level conversion.")
            return level

        NEW_SYSTEM_MAX_NUMBER = max(target_level_list)
        CURRENT_SYSTEM_RATING_NUMBER = level
        CURRENT_SYSTEM_MAX = max(current_level_list)
    except Exception as e:
        logger.error("Error occured in while converting levels:", e)
        utils.raise_exception(e=e)
    return round(
        NEW_SYSTEM_MAX_NUMBER * CURRENT_SYSTEM_RATING_NUMBER / CURRENT_SYSTEM_MAX, 1
    )


async def update_level(request_body, current_level, club_id):
    court_ids_list = request_body.court_ids
    court_id = [ObjectId(court_id) for court_id in court_ids_list]
    court_sport_types = await database.get_court_sport_types_db(court_ids=court_id)
    # Check if court_sport_types is not empty
    if not court_sport_types:
        utils.raise_exception(
            message="No court sport types found for the given court ids",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    # Determine the sport type
    sport_types = court_sport_types[0].get("sport_type", {})
    if not sport_types:
        utils.raise_exception(
            message="No valid sport type found",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    sport_type = str(sport_types).upper()
    result = await internal.get_club_info_detail_response(club_id)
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
        updated_level = await database.convert_player_level(
            level=current_level,
            sport_type=sport_type,
            current_system=matching_system,
            target_system=DEFAULT_LEVEL_SYSTEM[sport_type],
        )
    return updated_level
