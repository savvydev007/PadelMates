from datetime import datetime

import pytz

import database
import internal
from CONSTANTS import NOTIFICATION_PAYLOAD_ACTIVITY_TYPE
from utils.translation import activity_notification_translate


async def create_payload_and_send_notifications(
    club_id=None,
    activity_records_id=None,
    request_body=None,
    from_court_id=None,
    user=None,
    activity_type=None,
):
    # Get activity record
    activity_record = await internal.get_one_activitydb(activity_records_id)
    # Get player ids
    player_ids = await internal.get_player_list_db(activity_records_id)
    player_id_list = [player["player_id"] for player in player_ids]

    # Get player infos
    player_infos = await database.get_players_info_for_notification(
        player_ids=player_id_list
    )
    club_info = await database.get_club_name_photo_db(club_id=club_id)
    court_info = await internal.get_court_info(activity_record["court_ids"][0])
    court_name = court_info.get("name")
    date = get_formatted_datetime(
        request_body.start_datetime, club_info.get("timezone")
    )

    # Initialize variables
    training_only = False
    player_notif_list = []

    # Iterate over player infos
    for player_info in player_infos:
        lang = player_info.get("lang", "en")

        # Determine activity type and match type
        if activity_type is None:
            activity_type = NOTIFICATION_PAYLOAD_ACTIVITY_TYPE.get(
                activity_record.get("activity_type")
            )
            match_type = (
                request_body.match_type
                if activity_type == "Game"
                else NOTIFICATION_PAYLOAD_ACTIVITY_TYPE.get(
                    activity_record.get("activity_type")
                )
            )
        else:
            match_type = NOTIFICATION_PAYLOAD_ACTIVITY_TYPE.get(
                activity_record.get("activity_type")
            )

        if activity_type == "training":
            training_only = True

        # Translate notification message
        message_body = activity_notification_translate(
            {
                "translation_type": "NOTIFICATION",
                "lang": lang,
                "activity_type": "training"
                if activity_record.get("activity_type") == "Training"
                else activity_type,
                "date": date,
                "club_name": club_info["name"],
                "court_name": court_name,
            }
        )

        # Append notification details to player notification list
        player_notif_list.append(
            {
                "userId": player_info.get("userId"),
                "firebaseUID": player_info.get("firebaseUID"),
                "name": player_info.get("name"),
                "fcmToken": player_info.get("fcmToken"),
                "email": player_info.get("email"),
                "imageUrl": club_info["photo_url"],
                "title": club_info["name"],
                "body": message_body,
                "payload": {
                    "id": activity_records_id,
                    "type": "tournament" if training_only else activity_type,
                    "matchType": match_type,
                    "email": club_info["email"],
                    "profileType": "club",
                    "club_id": club_id,
                },
            }
        )
    # Send notifications
    await database.create_send_same_notifications_to_players(
        notifications_list=player_notif_list
    )


def get_formatted_datetime(start_datetime, timezone_str="UTC"):
    if start_datetime is not None:
        # Convert milliseconds to seconds
        start_datetime_seconds = start_datetime / 1000

        # Create a datetime object from the timestamp in UTC
        start_datetime_utc = datetime.fromtimestamp(start_datetime_seconds, pytz.utc)

        # Convert the datetime object to the desired timezone
        target_timezone = pytz.timezone(timezone_str)
        start_datetime_target = start_datetime_utc.astimezone(target_timezone)

        # Format the datetime object
        return start_datetime_target.strftime("%Y-%m-%d %H:%M")
    else:
        return None
