from bson import ObjectId

import database
import utils
from CONSTANTS import COLLECTION_ACTIVITY_TYPE, DBInfo
from database import mongodb_client


async def create_chat_channel_from_record_db(activity_record):
    """
    Create a chat channel document in the database based on the provided activity record.

    Parameters:
    - activity_record (dict): The activity record containing information for creating the chat channel.
    """

    try:
        # Extract necessary information from the activity record
        record_id = activity_record.get("_id")
        club_id = activity_record.get("club_id")
        activity_type: str = activity_record.get("activity_type", "")
        record_activity_id = activity_record.get("activity_id")
        activity_record_players = activity_record.get("players", [])

        # Filter players which are not in lock_slots
        non_lock_slots_players_firebase_user_ids = list(
            filter(lambda player: "lock_slot" not in player, activity_record_players)
        )

        # Retrieve full information about the club from the database
        club_info = await database.get_club_full_info_from_db(id=club_id)
        participants = []

        if club_info:
            # Initialize participants list with club information
            participants.append(
                {
                    "userId": club_info.get("_id"),
                    "name": club_info.get("name", ""),
                    "image": club_info.get("photo_url", ""),
                }
            )

        # Retrieve information about the activity from the database
        activity = mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[activity_type]
        ].find_one({"_id": ObjectId(record_activity_id)})

        # Add information about the activity manager (if available) to the participants list
        if activity:
            if activity.get("managed_by"):
                managed_by_info = await database.get_staff_id_name_photo_db(
                    activity.get("managed_by")
                )
                if managed_by_info:
                    participants.append(
                        {
                            "userId": managed_by_info.get("_id"),
                            "name": managed_by_info.get("name", ""),
                            "image": managed_by_info.get("photo_url", ""),
                        }
                    )

            # Fetch user info of non lock slots players
            non_lock_slots_players = (
                await database.get_player_users_mongo_id_name_photo(
                    player_ids=non_lock_slots_players_firebase_user_ids
                )
            )
            # Updated the participants list for non lock slots players
            for player in non_lock_slots_players:
                participants.append(
                    {
                        "userId": player.get("mongo_id"),
                        "name": player.get("name", ""),
                        "image": player.get("photo_url", ""),
                    }
                )

            # Create a chat channel document in the database
            chat_channel = await database.create_chatchannel_doc_db(
                chatchannels_doc={
                    "_id": ObjectId(record_id),
                    "name": activity.get("title"),
                    "image": club_info.get("photo_url", "") if club_info else "",
                    "gameType": activity_type.lower(),
                    "chatType": "group",
                    "participants": participants,
                }
            )
            return chat_channel
        return None
    except Exception as e:
        utils.raise_exception(e=e)


async def create_chat_channel_for_series_match(
    match_id: str, player_list: list, league_data: dict
):
    """
    Create a chat channel document in the database based on the provided series match.
    Args:
       match_id (str): match identifier
       player_list (list): list of match player info
       league_data (dict): league data
    """

    try:
        participants = []
        # Updated the participants list for non lock slots players
        for player in player_list:
            participants.append(
                {
                    "userId": player.get("userId"),
                    "name": player.get("name", ""),
                    "image": player.get("imageUrl", ""),
                }
            )

        # Create a chat channel document in the database
        chat_channel = await database.create_chatchannel_doc_db(
            chatchannels_doc={
                "_id": ObjectId(match_id),
                "name": f"League {league_data.get('name')} match",
                "image": league_data.get("profilePic"),
                "gameType": "series_match",
                "chatType": "group",
                "participants": participants,
            }
        )

        return chat_channel
    except Exception as e:
        utils.raise_exception(e=e)
