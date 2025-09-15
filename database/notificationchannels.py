from typing import Any, Dict, List

from firebase_admin import messaging

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from log import logger

from .mongo_connect import mongodb_client


async def create_send_custom_notifications_to_players(
    notifications_list: List[Dict[str, Any]]
) -> None:
    """Create and send custom notifications to players

    Args:
        notifications_list (List[Dict[str, Any]]): List of notification dictionaries
    """

    try:
        notification_insert_list = []

        # Sends max 500 notifications at a time
        for i in range(0, len(notifications_list), 500):
            notification_list = notifications_list[i : i + 500]

            messages = []
            for notification_dict in notification_list:
                notification_insert_list.append(
                    schemas.NotificationChannel(**notification_dict).dict(
                        exclude_none=True
                    )
                )

                messages.append(
                    messaging.Message(
                        data=notification_dict.get("payload"),
                        notification=messaging.Notification(
                            title=notification_dict.get("title", ""),
                            body=notification_dict.get("body", ""),
                        ),
                        token=notification_dict.get("fcmToken") or "no-token-found",
                    )
                )

            response = messaging.send_all(messages)
            # See the BatchResponse reference documentation
            # for the contents of response.
            logger.info(f"{response.success_count} messages were sent successfully")

        # Insert notifications to database
        inserted_result = mongodb_client[DBInfo.database][
            CollInfo.notificationchannels
        ].insert_many(notification_insert_list)

        logger.info(f"Inserted {len(inserted_result.inserted_ids)} notifications")

    except Exception as e:
        utils.raise_exception(e=e)


async def create_send_same_notifications_to_players(
    notifications_list: List[Dict[str, Any]],
) -> None:
    """Create and send same title and body notifications to players with multicast

    Args:
        notifications_list (List[Dict[str, Any]]): List of player dictionaries
    """

    try:
        notification_insert_list = []

        # Sends max 500 notifications at a time
        for i in range(0, len(notifications_list), 500):
            notification_list = notifications_list[i : i + 500]

            player_tokens = set()
            for notification_dict in notification_list:
                notification_insert_list.append(
                    schemas.NotificationChannel(**notification_dict).dict(
                        exclude_none=True
                    )
                )
                player_tokens.add(notification_dict.get("fcmToken") or "no-token-found")

            messages = messaging.MulticastMessage(
                tokens=list(player_tokens),
                data=notification_dict.get("payload"),
                notification=messaging.Notification(
                    title=notification_dict.get("title", ""),
                    body=notification_dict.get("body", ""),
                ),
            )

            response = messaging.send_multicast(messages)
            # See the BatchResponse reference documentation
            # for the contents of response.
            logger.info(f"{response.success_count} messages were sent successfully")

        # Insert notifications to database

        if len(notification_insert_list) > 0:
            inserted_result = mongodb_client[DBInfo.database][
                CollInfo.notificationchannels
            ].insert_many(notification_insert_list)

            logger.info(f"Inserted {len(inserted_result.inserted_ids)} notifications")

    except Exception as e:
        utils.raise_exception(e=e)


async def create_send_a_notification_to_player(
    notification_dict: Dict[str, Any],
) -> None:
    """Create and send one notification to a player

    Args:
        notification_dict (Dict[str, Any]): Notification dictionary
    """

    try:
        message = messaging.Message(
            data=notification_dict.get("payload"),
            notification=messaging.Notification(
                title=notification_dict.get("title", ""),
                body=notification_dict.get("body", ""),
            ),
            token=notification_dict.get("fcmToken") or "no-token-found",
        )
        response = messaging.send(message)
        # See the BatchResponse reference documentation
        # for the contents of response.
        logger.info(f"{response.success_count} messages were sent successfully")

        # Insert notification to database
        inserted_result = mongodb_client[DBInfo.database][
            CollInfo.notificationchannels
        ].insert_one(
            schemas.NotificationChannel(**notification_dict).dict(exclude_none=True)
        )

        logger.info(f"Inserted {inserted_result.inserted_id} notification")

    except Exception as e:
        utils.raise_exception(e=e)


async def create_send_same_notifications_to_players_series_game(
    notifications_list: List[Dict[str, Any]],
) -> None:
    """Create and send same title and body notifications to players with multicast

    Args:
        notifications_list (List[Dict[str, Any]]): List of player dictionaries
    """

    try:
        notification_insert_list = []

        # Sends max 500 notifications at a time
        for i in range(0, len(notifications_list), 500):
            notification_list = notifications_list[i : i + 500]

            player_tokens = set()
            for notification_dict in notification_list:
                notification_insert_list.append(
                    schemas.NotificationChannelSeriesGame(**notification_dict).dict(
                        exclude_none=True
                    )
                )
                player_tokens.add(notification_dict.get("fcmToken") or "no-token-found")

            messages = messaging.MulticastMessage(
                tokens=list(player_tokens),
                data=notification_dict.get("payload"),
                notification=messaging.Notification(
                    title=notification_dict.get("title", ""),
                    body=notification_dict.get("body", ""),
                ),
            )

            response = messaging.send_multicast(messages)
            # See the BatchResponse reference documentation
            # for the contents of response.
            logger.info(f"{response.success_count} messages were sent successfully")

        # Insert notifications to database
        inserted_result = mongodb_client[DBInfo.database][
            CollInfo.notificationchannels
        ].insert_many(notification_insert_list)

        logger.info(f"Inserted {len(inserted_result.inserted_ids)} notifications")

    except Exception as e:
        utils.raise_exception(e=e)
