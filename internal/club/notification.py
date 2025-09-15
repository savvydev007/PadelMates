from typing import List, Optional

from firebase_admin import messaging

import database
import utils
from database import get_players_fcm_token


async def send_one_notification(player_id: str, title: str, message: str):
    """
    Send notification to one registered player.

    Args:
       player_id: str (Firebase ID)
       title: str
       message: str

    Returns:
        str
    """

    token = await get_players_fcm_token([player_id])
    message = messaging.Message(
        notification=messaging.Notification(title=title, body=message), token=token[0]
    )
    if messaging.send(message):
        return "Notification sent successfully."
    else:
        return "Failed to send notification."


async def send_multicast_notification(player_ids: List[str], title: str, message: str):
    """
    Send notification to multiple registered players.

    Args:
       player_id: List[str] (Firebase ID)
       title: str
       message: str

    Returns:
        str
    """

    tokens = await get_players_fcm_token(player_ids)
    message = messaging.MulticastMessage(
        notification=messaging.Notification(title=title, body=message), tokens=tokens
    )
    response = messaging.send_multicast(message)
    count = sum(1 for result in response.responses if result.success)
    if count == len(tokens):
        return "Notifications sent successfully."
    elif count == 0:
        return "Failed to send notifications."
    else:
        return "Some notifications were not sent."


async def global_notification_filter(
    all_player_infos, notification_filter: Optional[str] = ""
):
    """
    Apply global notification filter to player_infos.

    Args:
       all_player_infos: list of player notification information
       notification_filter: Book Court, Match, Training, Tournament, invitaions

    Returns:
        filtered out list of player notification information
    """
    try:
        player_mongo_ids = [item["userId"] for item in all_player_infos]
        player_infos = []
        player_notif_settings_info = await database.get_global_notification_settings(
            player_mongo_ids
        )
        for item, temp_info in zip(player_notif_settings_info, all_player_infos):
            if item["allNotifications"]:
                if notification_filter == "" or notification_filter not in item.keys():
                    player_infos.append(temp_info)
                elif item[notification_filter]:
                    player_infos.append(temp_info)
        return player_infos
    except Exception as e:
        utils.raise_exception(e=e)


async def club_notification_filter(club_id, all_player_infos, notification_filter):
    """
    Apply club notification filter to player_infos.

    Args:
        club_id: str
       all_player_infos: list of player notification information
       notification_filter: Book Court, Match, Training, Tournament, invitaions

    Returns:
        filtered out list of player notification information
    """
    try:
        player_firebase_ids = [item["firebaseUID"] for item in all_player_infos]
        player_infos = []
        player_notif_settings_info = await database.get_club_notification_settings(
            club_id, player_firebase_ids
        )
        for item, temp_info in zip(player_notif_settings_info, all_player_infos):
            if notification_filter == "" or notification_filter not in item.keys():
                player_infos.append(temp_info)
            elif item[notification_filter]:
                player_infos.append(temp_info)
        return player_infos
    except Exception as e:
        utils.raise_exception(e=e)


async def notification_filter(club_id, timezone, all_player_infos, notification_filter):
    """
    Apply all notification filters to player_infos.

    Args:
       club_id: str
       timezone: str
       all_player_infos: list of player notification information
       notification_filter: Book Court, Match, Training, Tournament, invitaions

    Returns:
        filtered out list of player notification information
    """
    try:
        all_player_infos = await global_notification_filter(
            all_player_infos, notification_filter
        )
        all_player_infos = await club_notification_filter(
            club_id, all_player_infos, notification_filter
        )
        return all_player_infos
    except Exception as e:
        utils.raise_exception(e=e)
