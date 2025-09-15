from typing import Any, Dict, List, Optional

from bson.objectid import ObjectId
from pydantic import EmailStr
from pymongo.results import InsertOneResult

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def insert_new_user_db(player_info: Dict[str, Any]) -> InsertOneResult:
    """Inserts a new user into the database

    Args:
        request_body (dict): User data provided by the user

    Raises:
        HTTPException: 400 if any error occurs

    Returns:
        InsertOneResult: Result of the insertion
    """

    try:
        inserted_player = mongodb_client[DBInfo.database][CollInfo.users].insert_one(
            player_info
        )

    except Exception as e:
        utils.raise_exception(e=e)

    return inserted_player


async def get_player_user_id_name_photo_db(player_id: str):
    """Get player name and photo by player id.

    Args:
        player_id (str): Player id.

    Returns:
        Dict[str, str]: Player name and photo.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id},
            {"_id": "$firebaseUID", "name": 1, "photo_url": "$profilePic"},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_user_name_photo_db(player_id: str):
    """Get player name and photo by player id.

    Args:
        player_id (str): Player id.

    Returns:
        Dict[str, str]: Player name and photo.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id},
            {"_id": 0, "name": 1, "photo_url": "$profilePic"},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_user_name_photo_or_doesnt_exists(player_id: str):
    """Get player name and photo by player id.

    Args:
        player_id (str): Player id.

    Returns:
        Dict[str, str]: Player name and photo.
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id},
            {"_id": 0, "name": 1, "photo_url": "$profilePic"},
        ) or {"name": "USER_DOES_NOT_EXIST", "photo_url": None}

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_users_mongo_id_name_photo(player_ids: List[str]):
    """Get player name and photo by player id.

    Args:
        player_ids (List[str]): Player ids.

    Returns:
        List[Dict[str, str]]: Players mongo id, name and photo.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {
                    "_id": 0,
                    "player_id": "$firebaseUID",
                    "mongo_id": {"$toString": "$_id"},
                    "name": 1,
                    "photo_url": "$profilePic",
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def check_player_user_email_exists(email: EmailStr):
    """Check if player email already exists.

    Args:
        email (EmailStr): Player email.

    Returns:
        bool: True if player email exists, False otherwise.
    """

    try:
        return (
            mongodb_client[DBInfo.database][CollInfo.users].find_one(
                {"email": email},
                {"_id": 1},
            )
            is not None
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def check_player_user_id_exists(player_id: str):
    """Check if player email already exists.

    Args:
        email (EmailStr): Player email.

    Returns:
        bool: True if player email exists, False otherwise.
    """

    try:
        return (
            mongodb_client[DBInfo.database][CollInfo.users].find_one(
                {"firebaseUID": player_id},
                {"_id": "$firebaseUID"},
            )
        ) is not None

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_user_info_db(player_id: str):
    """Get player info by player id
        - _id,
        - name,
        - email,
        - photo_url
        - phone_number

    Args:
        player_id (str): Player id.

    Returns:
        Dict[str, str]: Player info.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id},
            {
                "_id": "$firebaseUID",
                "mongodb_id": "$_id",
                "name": 1,
                "email": 1,
                "photo_url": "$profilePic",
                "phone_number": "$phone",
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_user_mongodb_id(player_id: str):
    """Get player mongodb id by player id.

    Args:
        player_id (str): Player id.

    Returns:
        str: Player mongodb id.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id},
            {"_id": {"$toString": "$_id"}, "email": 1, "gender": 1, "ageRange": 1},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_user_stat_info_or_doesnt_exists(player_ids: list):
    """Get multiple players' full info by player ids.

    Args:
        player_ids (list): List of player ids.

    Returns:
        List[Dict[str, Any]]: List of players' full info.
    """
    try:
        cursor = mongodb_client[DBInfo.database][CollInfo.users].find(
            {"firebaseUID": {"$in": player_ids}},
            {
                "_id": 0,
                "firebaseUID": 1,
                "mongodb_id": "$_id",
                "name": 1,
                "photo_url": "$profilePic",
                "rating": 1,
                "game": "$noOfGames",
                "coaching": "$noOfTrainings",
                "tournament": "$noOfTournaments",
            },
        )
        players_info = list(cursor)

        # Handle missing players
        existing_player_ids = {info["firebaseUID"] for info in players_info}
        for player_id in player_ids:
            if player_id not in existing_player_ids:
                players_info.append(
                    {
                        "firebaseUID": player_id,
                        "mongodb_id": "USER_DOES_NOT_EXIST",
                        "name": "USER_DOES_NOT_EXIST",
                        "photo_url": None,
                        "rating": 0,
                        "game": 0,
                        "coaching": 0,
                        "tournament": 0,
                    }
                )

        return players_info

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_player_user_full_info():
    """Get player full info by player id.

    Returns:
        List[Dict[str, Any]]: Player full info.
    """

    try:
        players_list = list(mongodb_client[DBInfo.database][CollInfo.users].find())
        if not players_list:
            return []

        for player in players_list:
            player["mongodb_id"] = str(player.pop("_id", None))
            player["_id"] = player.pop("firebaseUID", None)
            player["photo_url"] = player.pop("profilePic", None)
            player["phone_number"] = player.pop("phone", None)
            player["game"] = player.pop("noOfGames", 0)
            player["coaching"] = player.pop("noOfTrainings", 0)
            player["tournament"] = player.pop("noOfTournaments", 0)

        return players_list
    except Exception as e:
        utils.raise_exception(e=e)


async def valid_player_user_id_list(player_ids: List[str]):
    """Get player full info by player id.

    Args:
        player_ids (List[str]): Player id.

    Returns:
        List[Dict[str, Any]]: Player full info.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {"_id": "$firebaseUID"},
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_user_full_info(player_id: str):
    """Get player full info by player id.

    Args:
        player_id (str): Player id.

    Returns:
        List[Dict[str, Any]]: Player full info.
    """

    try:
        player = mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id}
        )

        if not player:
            return {
                "_id": "USER_DOES_NOT_EXIST",
                "name": "USER_DOES_NOT_EXIST",
                "photo_url": None,
            }

        player["mongodb_id"] = str(player.pop("_id", None))
        player["_id"] = player.pop("firebaseUID", None)
        player["photo_url"] = player.pop("profilePic", None)
        player["phone_number"] = player.pop("phone", None)
        player["game"] = player.pop("noOfGames", 0)
        player["coaching"] = player.pop("noOfTrainings", 0)
        player["tournament"] = player.pop("noOfTournaments", 0)

        return player
    except Exception as e:
        utils.raise_exception(e=e)


async def check_player_user_ids_exist(player_ids: List[str]):
    """Checks if the player ids exist in the players collection or not

    Args:
        player_ids (List[str]): List of player ids

    Returns:
        bool: True if all the player ids exist in the players collection, False otherwise
    """

    return mongodb_client[DBInfo.database][CollInfo.users].count_documents(
        {"firebaseUID": {"$in": player_ids}}
    ) == len(player_ids)


async def get_chat_players_info(player_ids: List[str]):
    """Get player userIds, name and image by player ids.

    Args:
        player_ids (List[str]): Player ids.

    Returns:
        List[Dict[str, Any]]: Player userIds, name and image.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {
                    "_id": 0,
                    "userId": "$firebaseUID",
                    "name": 1,
                    "image": "$profilePic",
                },
            )
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_players_fcm_token(player_ids: List[str]):
    """Get player FCM token to send message.

    Args:
        player_ids (List[str]): Player ids.

    Returns:
        List[str] of tokens.
    """

    try:
        token_docs = list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {
                    "fcmToken": 1,
                },
            )
        )
        return [token["fcmToken"] for token in token_docs]
    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_mongo_id(player_id: str):
    """Get player mongo id by player id.

    Args:
        player_id (str): Player id.

    Returns:
        str: Player mongo id.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id},
            {"_id": 0, "mongodb_id": {"$toString": "$_id"}},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_players_mongo_ids(player_ids: List[str]):
    """Get player mongo id by player id.

    Args:
        player_id (str): Player id.

    Returns:
        str: Player mongo id.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {"_id": {"$toString": "$_id"}, "firebaseUID": 1},
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_firebase_ids(player_ids: List[ObjectId]):
    """Get player mongo id by player id.

    Args:
        player_id List[str]: Player ids.

    Returns:
        [{
            player_id: firebaseUID
        }].
    """

    try:
        docs = mongodb_client[DBInfo.database][CollInfo.users].find(
            {"_id": {"$in": player_ids}},
            {"_id": 0, "mongodb_id": {"$toString": "$_id"}, "firebaseUID": 1},
        )
        return {doc["mongodb_id"]: doc["firebaseUID"] for doc in docs}

    except Exception as e:
        utils.raise_exception(e=e)


async def get_players_info_for_notification(player_ids: List[str]):
    """Get player info for notification.

    Args:
        player_ids List[str]: Player ids.

    Returns:
        [{
            player_id: firebaseUID
        }].
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {
                    "_id": 0,
                    "userId": {"$toString": "$_id"},
                    "firebaseUID": 1,
                    "email": 1,
                    "fcmToken": 1,
                    "name": 1,
                    "imageUrl": "$profilePic",
                    "lang": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_players_email(player_ids: List[str]):
    """Get players email.

    Args:
        player_ids List[str]: Player ids.

    Returns:
        [{
            email: email
        }].
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {"_id": 0, "email": 1, "firebaseUID": 1, "name": 1},
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_participant_infos_db(
    player_ids: List[str],
):
    """Get participant info.

    Args:
        player_ids (List[str]): Player ids.

    Returns:
        List[Dict[str, Any]]: Participant info.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {
                    "_id": 0,
                    "email": 1,
                    "player_id": "$firebaseUID",
                    "user_id": {"$toString": "$_id"},
                    "name": 1,
                    "photo_url": "$profilePic",
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_players_info_for_notification_by_mongodb_ids(player_ids: List[ObjectId]):
    """Get player info for notification with player id.

    Args:
        player_ids List[str]: Player ids.

    Returns:
        [{
            player_id: firebaseUID
        }].
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"_id": {"$in": player_ids}},
                {
                    "_id": 0,
                    "userId": {"$toString": "$_id"},
                    "firebaseUID": 1,
                    "email": 1,
                    "fcmToken": 1,
                    "name": 1,
                    "imageUrl": "$profilePic",
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_followers_user_info_db(player_ids: List[str]):
    """Get user info for followers with player ids.

    Args:
        player_ids (List[str]): Player ids.

    Returns:
        List[Dict[str, str]]: Players details.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {
                    "_id": 0,
                    "player_id": "$firebaseUID",
                    "mongo_id": {"$toString": "$_id"},
                    "email": 1,
                    "name": 1,
                    "photo_url": "$profilePic",
                    "phone": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def search_players_by_name_db(
    player_name: Optional[str], player_ids: List[str], limit: int = 0, skip: int = 0
):
    """Search players by name.

    Args:
        player_name (str): Player name.
        player_ids (List[str]): Player ids.
        limit (int): Limit.
        skip (int): Skip.

    Returns:
        List[Dict[str, str]]: Players details.
    """

    try:
        aggregate_pipeline: List[Dict[str, Any]] = []

        if player_name:
            search_filter: Dict[str, Any] = {
                "$search": {
                    "index": "player_name_search",
                }
            }

            # Check for Email
            if "@" in player_name:
                search_filter = {
                    "$match": {
                        "email": {"$regex": player_name, "$options": "i"},
                    }
                }

            # Check for Phone
            elif (
                player_name.replace("+", "")
                .replace("-", "")
                .replace(" ", "")
                .isnumeric()
            ):
                search_filter = {
                    "$match": {
                        "phone": {"$regex": player_name, "$options": "i"},
                    }
                }

            # Check for _id ObjectId
            elif ObjectId.is_valid(player_name):
                search_filter = {
                    "$match": {
                        "_id": ObjectId(player_name),
                    }
                }

            # Check for firebaseUID
            elif len(player_name) == 28 and " " not in player_name:
                search_filter["$search"]["text"] = {
                    "path": "firebaseUID",
                    "query": player_name,
                }

            # Check for name and email
            else:
                search_filter["$search"]["compound"] = {
                    "should": [
                        {
                            "autocomplete": {
                                "query": player_name,
                                "path": "name",
                            }
                        },
                        {
                            "autocomplete": {
                                "query": player_name,
                                "path": "email",
                            }
                        },
                    ]
                }

            aggregate_pipeline.append(search_filter)

        match_filter = {
            "$match": {
                "firebaseUID": {"$in": player_ids},
                "activated": {"$ne": False},
            }
        }
        aggregate_pipeline.append(match_filter)

        limit_filter = {"$limit": limit}
        skip_filter = {"$skip": skip}

        if skip > 0:
            aggregate_pipeline.append(skip_filter)

        if limit > 0:
            aggregate_pipeline.append(limit_filter)

        project_filter = {
            "$project": {
                "_id": 0,
                "email": 1,
                "firebase_id": "$firebaseUID",
                "mongo_id": {"$toString": "$_id"},
                "phone": 1,
                "name": 1,
                "photo_url": "$profilePic",
                # "score": {"$meta": "textScore"},
            }
        }
        aggregate_pipeline.append(project_filter)

        return list(
            mongodb_client[DBInfo.database][CollInfo.users].aggregate(
                aggregate_pipeline
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_user_player_info_db(player_id: str):
    """Get player info for event logs.

    Args:
        player_id (str): Player firebase id.

    Returns:
        Dict[str, str]: club name and photo.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.users].find_one(
            {"firebaseUID": player_id},
            {
                "_id": 0,
                "user_mongo_id": {"$toString": "$_id"},
                "user_firebase_id": "$firebaseUID",
                "user_email": "$email",
                "user_name": "$name",
                "user_photo": "$profilePic",
                "user_phone": "$phone",
            },
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_user_names_db(player_ids: List[str]):
    """Get user names given firebaseIDs.

    Args:
        player_ids (List[str]): Player firebase ids.

    Returns:
        List[Dict[str, str]]: Players name.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {
                    "_id": 0,
                    "player_id": "$firebaseUID",
                    "name": 1,
                },
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)
