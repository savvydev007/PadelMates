import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

import pytz
import requests
from bson.objectid import ObjectId
from firebase_admin import messaging
from pymongo import UpdateOne
from tqdm import tqdm

import database
import external_endpoint
import internal
import schemas
import utils
from CONSTANTS import (
    COLLECTION_ACTIVITY_TYPE,
    NOTIFICATION_PAYLOAD_ACTIVITY_TYPE,
    CollInfo,
    DBInfo,
)
from database import (
    create_send_same_notifications_to_players,
    get_club_full_info_from_db,
    get_player_user_info_db,
    mongodb_client,
)
from log import logger

# def expiration_check(expired_docs):
#     try:
#         to_be_removed = []

#         for doc in expired_docs:
#             activity_booking = mongodb_client[DBInfo.database][COLLECTION_ACTIVITY_TYPE[doc["activity_type"]]].find_one(  # type: ignore
#                 {"_id": ObjectId(doc["activity_id"])},  # type: ignore
#                 {"cancellation": 1},
#             )
#             if "cancellation" in activity_booking.keys() and activity_booking["cancellation"] is not None:  # type: ignore
#                 if len(doc["players"]) >= activity_booking["cancellation"]["min_no_player"]:  # type: ignore
#                     mongodb_client[DBInfo.database][
#                         CollInfo.activity_records
#                     ].update_one({"_id": doc["_id"]}, {"$set": {"expire_at": None}})
#                 else:
#                     to_be_removed.append(doc)
#             elif doc["activity_type"] == "Match" and doc["expire_at"] is not None:
#                 if doc["start_datetime"] <= int(time.time() * 1000):
#                     continue
#                 to_be_removed.append(doc)

#         return to_be_removed
#     except Exception as e:
#         utils.raise_exception(e=e)


# def send_notification(start_datetime, all_player_ids, activity, extra_message):
#     try:

#         activity_start = datetime.fromtimestamp(round(start_datetime / 1000.0))
#         # Format the day with a suffix
#         day = activity_start.strftime("%d")
#         suffix = (
#             "th"
#             if 11 <= int(day) <= 13
#             else {1: "st", 2: "nd", 3: "rd"}.get(int(day) % 10, "th")
#         )
#         formatted_day = f"{day}{suffix}"

#         # Convert UTC time to the desired format
#         readable_time = activity_start.strftime(f"{formatted_day} %B, %I %p")

#         token_docs = list(
#             mongodb_client[DBInfo.database][CollInfo.users].find(
#                 {"firebaseUID": {"$in": all_player_ids}}, {"fcmToken": 1}
#             )
#         )
#         # Send notification
#         title = f"{activity} cancellation"
#         message = f"A {activity} scheduled to start on {readable_time} has been cancelled. {extra_message}"
#         tokens = [token["fcmToken"] for token in token_docs]
#         message = messaging.MulticastMessage(
#             notification=messaging.Notification(title=title, body=message),
#             tokens=tokens,
#         )

#         _ = messaging.send_multicast(message)

#     except Exception as e:
#         utils.raise_exception(e=e)


# def refund_player(club_id, activity_record_id, activity_type, player_ids):
#     # sourcery skip: raise-specific-error
#     try:

#         resp = external_endpoint.club_auto_refund_activity_without_auth(
#             club_id=club_id,
#             activity_record_id=activity_record_id,
#             activity_type=activity_type.lower(),
#             player_ids=player_ids,
#             reason="Auto Cancellation by club.",
#         )

#         if not resp["success"]:
#             raise Exception("An error occurred while refunding players.")
#         mapping = []
#         for item in resp["refundResponse"]:
#             if "refundStatus" in item.keys():
#                 mapping.append(
#                     {"playerId": item["playerId"], "refundStatus": item["refundStatus"]}
#                 )
#             else:
#                 mapping.append(
#                     {"playerId": item["playerId"], "refundStatus": "REFUND_FAILED"}
#                 )
#         return mapping

#     except Exception as e:
#         utils.raise_exception(e=e)


# def remove_expired_record():
#     """Remove expired records from activity_records collection and update activity_joins collection accordingly."""

#     all_expired_docs = list(
#         mongodb_client[DBInfo.database][CollInfo.activity_records].find(
#             {"expire_at": {"$lte": datetime.now(timezone.utc)}},
#             {
#                 "_id": 1,
#                 "activity_id": 1,
#                 "activity_type": 1,
#                 "start_datetime": 1,
#                 "expire_at": 1,
#                 "players": 1,
#             },
#         )
#     )

#     # Check if expiration conditions are met
#     expired_documents = expiration_check(all_expired_docs)

#     for doc in expired_documents:
#         if doc["activity_type"] == "Match":

#             mongodb_client[DBInfo.database][CollInfo.activity_joins].update_many(
#                 {
#                     "activity_record_id": str(doc["_id"]),
#                     "payment_method": "PAY DIRECT",
#                     "payment_status": "PENDING",
#                     "amount": {"$gt": 0},
#                     "player_ids": {"$in": doc["players"]},
#                     "removed": False,
#                 },
#                 {"$set": {"removed": True}},
#             )

#             updated_docs = list(
#                 mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
#                     {
#                         "activity_record_id": str(doc["_id"]),
#                         "payment_method": "PAY DIRECT",
#                         "payment_status": "PENDING",
#                         "amount": {"$gt": 0},
#                         "player_ids": {"$in": doc["players"]},
#                         "removed": True,
#                     },
#                     {"player_ids": 1},
#                 )
#             )
#             all_modified_ids = [player["player_ids"][0] for player in updated_docs]
#             mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
#                 {
#                     "_id": doc["_id"],
#                 },
#                 {
#                     "$pull": {"players": {"$in": all_modified_ids}},
#                     "$set": {"expire_at": None},
#                 },
#             )
#             extra_message = "Payment time has expired."
#         else:
#             mongodb_client[DBInfo.database][CollInfo.activity_joins].update_many(
#                 {
#                     "activity_record_id": str(doc["_id"]),
#                     "payment_method": "PAY DIRECT",
#                     "payment_status": "PAYMENT_SUCCESS",
#                     "amount": {"$gt": 0},
#                     "player_ids": {"$in": doc["players"]},
#                 },
#                 {"$set": {"removed": True}},
#             )

#             # Retrieve the ID of modified document
#             modified_docs = list(
#                 mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
#                     {
#                         "activity_record_id": str(doc["_id"]),
#                         "payment_method": "PAY DIRECT",
#                         "payment_status": "PAYMENT_SUCCESS",
#                         "amount": {"$gt": 0},
#                         "player_ids": {"$in": doc["players"]},
#                         "removed": True,
#                     },
#                     {
#                         "_id": 1,
#                         "club_id": 1,
#                         "activity_record_id": 1,
#                         "activity": 1,
#                         "player_ids": 1,
#                         "team": 1,
#                     },
#                 )
#             )

#             # Refund each player and get their ids
#             if len(modified_docs) > 0:
#                 team = modified_docs[0]["team"]
#                 all_modified_ids = []
#                 all_teams = []
#                 for item in modified_docs:
#                     all_modified_ids.extend(item["player_ids"])
#                     if team:
#                         all_teams.append(item["player_ids"])
#                 mapping = refund_player(
#                     modified_docs[0]["club_id"],
#                     modified_docs[0]["activity_record_id"],
#                     modified_docs[0]["activity"],
#                     all_modified_ids,
#                 )

#                 if not team:
#                     bulk_updates = [
#                         pymongo.UpdateOne(
#                             {
#                                 "activity_record_id": modified_docs[0][
#                                     "activity_record_id"
#                                 ],
#                                 "player_ids": [item["playerId"]],
#                             },
#                             {"$set": {"payment_status": item["refundStatus"]}},
#                         )
#                         for item in mapping
#                     ]
#                 else:
#                     final_list = []
#                     status_dict = {
#                         item["playerId"]: item["refundStatus"] for item in mapping
#                     }
#                     # Generate the final list based on the status and merged IDs
#                     for ids in all_teams:
#                         status = (
#                             "REFUND_SUCCESS"
#                             if any(
#                                 status_dict.get(id_) == "REFUND_SUCCESS" for id_ in ids
#                             )
#                             else "REFUND_FAILED"
#                         )
#                         final_list.append({"_id": ids, "status": status})

#                     bulk_updates = [
#                         pymongo.UpdateOne(
#                             {
#                                 "activity_record_id": modified_docs[0][
#                                     "activity_record_id"
#                                 ],
#                                 "player_ids": item["_id"],
#                             },
#                             {"$set": {"payment_status": item["status"]}},
#                         )
#                         for item in final_list
#                     ]
#                 # Update the activity join documents
#                 mongodb_client[DBInfo.database][CollInfo.activity_joins].bulk_write(
#                     bulk_updates
#                 )

#                 extra_message = "There were not enough players."

#             mongodb_client[DBInfo.database][CollInfo.activity_records].delete_one(
#                 {"_id": doc["_id"]}
#             )
#         if len(all_modified_ids) > 0:
#             # Send notification after activity has been deleted and players have been refunded
#             send_notification(
#                 doc["start_datetime"],
#                 all_modified_ids,
#                 doc["activity_type"],
#                 extra_message,
#             )


# def update_refund_failed():
#     """Update the REFUND_FAILED status"""

#     # Get the documents that have REFUND_FAILED status
#     try:
#         refund_failed_docs = list(
#             mongodb_client[DBInfo.database][CollInfo.transactions].find(
#                 {"status": "REFUND_FAILED"}
#             )
#         )
#     except Exception as e:
#         print(f"Error while fetching refund failed docs: {e}")

#     print(f"\nTotal Refund Failed Docs: {len(refund_failed_docs)}\n")
#     if refund_failed_docs:
#         print("Calling the Refund API for each doc......\n")

#     # For each doc get the activity record id and call the refund endpoint
#     for doc in tqdm(refund_failed_docs):
#         activity_records_id = doc.get("sourceId", None)
#         activity_id = doc.get("activityId", None)
#         club_id = doc.get("clubId", None)

#         if activity_records_id is None or club_id is None:
#             continue

#         # Call the Node JS Refund API for refund
#         try:
#             response_dict = external_endpoint.club_auto_refund_activity_without_auth(
#                 club_id=club_id,
#                 activity_record_id=activity_records_id,
#                 activity_type=doc["sourceType"].lower(),
#                 player_ids=[doc["userId"]],
#                 reason="Trying for Refund Again as it failed earlier",
#             )

#             print(f"\nREFUND RESPONSE: {response_dict}\n")

#         except Exception as e:
#             print(f"\nNode JS Refund Endpoint Error: {e}\n")

#         # Update the payment status in the club booking collection to the status of the transaction collection
#         if activity_id is not None:
#             try:
#                 mongodb_client[DBInfo.database][CollInfo.bookings].update_one(
#                     {"_id": ObjectId(activity_id)},
#                     {
#                         "$set": {
#                             "payment_status": response_dict["refundStatus"],
#                         }
#                     },
#                 )

#             except Exception as e:
#                 print(
#                     f"\nClub Bookings Collection 'payment_status' Update Error: {e}\n"
#                 )


async def deduct_expired_credits_from_player():
    """
    Deduct expired credits from players based on credit history remaining credits.

    This function retrieves all credit history entries that have expired and deducts the remaining credits
    from the respective players. After deduction, the credit history entries are marked as expired.
    """
    task_id = uuid.uuid4()
    logger.info(f"({task_id}) - Cronjob started - deduct_expired_credits_from_player")

    all_expired_credit_histories = await database.get_all_club_credits_to_expire_db()

    for club_credits in all_expired_credit_histories:
        await database.deduct_player_credits_db(
            club_id=club_credits.get("club_id"),
            player_id=club_credits.get("player_id"),
            credits=club_credits.get("remaining_credits", 0),
        )
        await database.expire_club_credits_db(club_credits_id=club_credits.get("_id"))

    logger.info(
        f"({task_id}) - Expired credits deducted from {len(all_expired_credit_histories)} credit histories"
    )
    logger.info(f"({task_id}) - Cronjob ended - deduct_expired_credits_from_player\n")


async def refund_payment_and_send_notification(
    payment_docs: List[Dict[str, Any]],
    notification_title: str,
    notification_body: str,
):  # sourcery skip: extract-method
    try:
        transaction_activity_type = {
            "TOURNAMENT": "Tournament",
            "TRAINING": "Training",
            "MATCH": "Match",
            "BOOKING": "Book Court",
        }
        task_id = uuid.uuid4()
        logger.info(
            f"({task_id}) - Cronjob started - refund_payment_and_send_notification"
        )
        user_ids_list = [ObjectId(item["userId"]) for item in payment_docs]
        user_docs = list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"_id": {"$in": user_ids_list}}
            )
        )
        user_payment_dict = {item["userId"]: item for item in payment_docs}
        club_id_list = [item["clubId"] for item in payment_docs]
        club_docs = list(
            mongodb_client[DBInfo.database][CollInfo.clubs].find(
                {"_id": {"$in": club_id_list}}, {"_id": 1, "email": 1}
            )
        )
        club_mail_dict = {item["_id"]: item["email"] for item in club_docs}

        if not user_docs:
            return

        # Refund the invalid transactions
        valid_refund_mongo_user_ids = []
        for item in payment_docs:
            try:
                valid_refunds = external_endpoint.club_auto_refund_activity_with_transaction_ids_without_auth(
                    transaction_ids=[item["_id"]],
                )
                logger.info(f"({task_id}) - Refund response: {valid_refunds}")
                valid_refund_mongo_user_ids.append(ObjectId(item["userId"]))

            except Exception as e:
                logger.error(f"({task_id}) - Error for transaction id: {item['_id']}")
                logger.info(f"({task_id}) - {e}")

        # Send notification to refunded users
        if valid_refund_mongo_user_ids:
            for player_info in user_docs:
                transaction_doc = user_payment_dict[str(player_info["_id"])]
                player_info["title"] = notification_title
                player_info["body"] = notification_body
                player_info["imageUrl"] = ""

                player_info["payload"] = {
                    "id": transaction_doc.get("sourceId", ""),
                    "type": NOTIFICATION_PAYLOAD_ACTIVITY_TYPE.get(
                        transaction_activity_type[transaction_doc["sourceType"]]
                    ),
                    "email": club_mail_dict[transaction_doc.get("clubId")],
                    "profileType": "club",
                    "club_id": transaction_doc.get("clubId"),
                }

            await create_send_same_notifications_to_players(
                notifications_list=user_docs
            )
        logger.info(
            f"({task_id}) - Cronjob ended - refund_payment_and_send_notification\n"
        )
    except Exception as e:
        utils.raise_non_http_exception(e)


def qt_delete_request_cron(
    qt_info, booking_id, court_ids, activity_id, activity_type, update=False
):
    try:
        headers = {
            "Authorization": f"Bearer {qt_info['jwtToken']}",
            "Content-Type": "application/json",
        }

        for court_id in court_ids:
            if court_id not in qt_info["objects"].keys():
                continue
            idx = qt_info["objects"][court_id]["object_id"]
            external_id = f"{str(booking_id)}-{str(idx)}-{str(court_id)[-3:]}"
            url = f"https://api.qt-systems.se/v1/bookings/x{external_id}"
            mongodb_client[DBInfo.database][
                COLLECTION_ACTIVITY_TYPE[activity_type]
            ].update_one(
                {"_id": ObjectId(activity_id)},
                {
                    "$set": {"qt_requests": 1},
                    "$push": {
                        "qt_tasks": {
                            "action": "DELETE",
                            "url": url,
                            "headers": headers,
                            "booking_id": external_id,
                        }
                    },
                },
            )
    except Exception as e:
        logger.info("Could not delete from QT.")
        return None


async def remove_auto_cancelled_training_tournament_match_activity_records():
    # sourcery skip: extract-method, for-append-to-extend
    """
    1. Remove expired records from activity_records collection
    2. Refund existing players and
    3. update activity_joins collection accordingly.
    """

    try:
        task_id = uuid.uuid4()
        logger.info(
            f"({task_id}) - Cronjob started - remove_auto_cancelled_training_tournament_match_activity_records"
        )

        # Get activity records that are expired
        expired_trainings_tournaments = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "activity_type": {"$in": ["Training", "Tournament", "Match"]},
                    "expire_at": {"$lte": datetime.now(timezone.utc)},
                },
                {
                    "_id": {"$toString": "$_id"},
                    "activity_id": 1,
                    "club_id": 1,
                    "activity_type": 1,
                    "expire_at": 1,
                    "players": 1,
                    "start_datetime": 1,
                    "qt_requests": 1,
                    "club_id": 1,
                    "court_ids": 1,
                },
            )
        )

        if not expired_trainings_tournaments:
            raise ValueError("No expired trainings or tournaments found")

        activity_record_ids = list(
            {doc["_id"] for doc in expired_trainings_tournaments}
        )

        activity_ids = list(
            {ObjectId(doc["activity_id"]) for doc in expired_trainings_tournaments}
        )

        # Get activity details
        training_details = list(
            mongodb_client[DBInfo.database][CollInfo.trainings].find(
                {"_id": {"$in": activity_ids}},
                {
                    "_id": 0,
                    "activity_id": {"$toString": "$_id"},
                    "min_no_player": "$cancellation.min_no_player",
                    "auto_cancel_time": "$cancellation.auto_cancel_time",
                    "activity": 1,
                    "type": "$training_type",
                },
            )
        )

        tournament_details = list(
            mongodb_client[DBInfo.database][CollInfo.tournaments].find(
                {"_id": {"$in": activity_ids}},
                {
                    "_id": 0,
                    "activity_id": {"$toString": "$_id"},
                    "min_no_player": "$cancellation.min_no_player",
                    "auto_cancel_time": "$cancellation.auto_cancel_time",
                    "activity": 1,
                    "type": "$tournament_type",
                },
            )
        )

        match_details = list(
            mongodb_client[DBInfo.database][CollInfo.matches].find(
                {
                    "_id": {"$in": activity_ids},
                    "cancellation": {"$exists": True},
                    "start_datetime": {"$gte": time.time() * 1000},
                },
                {
                    "_id": 0,
                    "activity_id": {"$toString": "$_id"},
                    "min_no_player": "$cancellation.min_no_player",
                    "auto_cancel_time": "$cancellation.auto_cancel_time",
                    "activity": 1,
                    "type": "$match_type",
                },
            )
        )

        activity_details = training_details + tournament_details + match_details

        if not activity_details:
            raise ValueError(
                "No activity details found for the expired activity_records"
            )

        # To get required activity data requiered for fetching activity while sending mail
        activity_record_activity_data = []

        # Check if no. of players in activity record is less than min_no_player
        activity_record_ids_to_remove = []
        qt_records_to_remove = []
        # activity_record_ids_to_update = []
        for activity_record in expired_trainings_tournaments:
            for activity_detail in activity_details:
                if activity_record["activity_id"] == activity_detail["activity_id"]:
                    if activity_record["activity_type"] == "Match" and (
                        time.time() * 1000 + activity_detail.get("auto_cancel_time", 0)
                        >= activity_record["start_datetime"]
                        and activity_detail.get("min_no_player", 0)
                        > len(activity_record.get("players", []))
                    ):
                        activity_record_ids_to_remove.append(activity_record["_id"])
                        qt_records_to_remove.append(activity_record)
                        player_id_list = activity_record.get("players", [])
                        activity_record_activity_data.append(
                            (
                                activity_record.get("club_id"),
                                activity_record.get("activity_id"),
                                activity_record.get("activity_type"),
                                activity_record.get("start_datetime"),
                                player_id_list,
                            )
                        )
                        break

                    elif len(activity_record["players"]) < activity_detail.get(
                        "min_no_player", 0
                    ):
                        activity_record_ids_to_remove.append(activity_record["_id"])
                        qt_records_to_remove.append(activity_record)
                        player_id_list = []
                        is_team = (
                            activity_detail.get("type", "").startswith("Team")
                            if activity_detail.get("activity", "") == "Tournament"
                            else False
                        )
                        if is_team:
                            for player in activity_record.get("players"):
                                player_id_list.extend(player)
                        else:
                            player_id_list = activity_record.get("players", [])
                        activity_record_activity_data.append(
                            (
                                activity_record.get("club_id"),
                                activity_record.get("activity_id"),
                                activity_record.get("activity_type"),
                                activity_record.get("start_datetime"),
                                player_id_list,
                            )
                        )
                        break
                    # else activity_record["activity_type"] in ["Tournament", "Training"]:
                    #     activity_record_ids_to_update.append(activity_record["_id"])
                    #     break

        # Check if no. of players in activity record is enough
        activity_record_ids_to_update = list(
            set(activity_record_ids) - set(activity_record_ids_to_remove)
        )

        if activity_record_ids_to_remove:
            # Remove activity records that are expired and have less players than min_no_player
            removed_activity_records = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].delete_many(
                {
                    "_id": {
                        "$in": [
                            ObjectId(item) for item in activity_record_ids_to_remove
                        ]
                    }
                }
            )
            logger.info(
                f"({task_id}) - Removed {removed_activity_records.deleted_count} activity records that are expired and have less players than min_no_player."
            )

            # Refund players from removed activity records
            # with club_auto_refund_activity_with_transaction_ids_without_auth
            # Get all transactions that was made for the removed activity records
            refund_transactions_list = list(
                mongodb_client[DBInfo.database][CollInfo.transactions].find(
                    {
                        "sourceId": {"$in": activity_record_ids_to_remove},
                        "paymentType": "PAYMENT",
                        "sourceType": {"$in": ["TRAINING", "TOURNAMENT", "MATCH"]},
                        "status": {
                            "$in": [
                                "PAYMENT_SUCCESS",
                                "PAYMENT_HOLD",
                            ]
                        },
                        "amount": {"$gt": 0},
                    },
                    {
                        "_id": {"$toString": "$_id"},
                        "userId": 1,
                        "sourceId": 1,
                        "sourceType": 1,
                        "creditUsed": 1,
                        "amount": 1,
                        "clubId": 1,
                        "activityId": 1,
                        "stripePaymentId": 1,
                    },
                )
            )

            # Refund players from removed activity records
            await refund_payment_and_send_notification(
                payment_docs=refund_transactions_list,
                notification_title="Refund for auto-cancelled activity due to insufficient players",
                notification_body="Your training/tournament/game was auto-cancelled due to insufficient players and the amount has been refunded.",
            )

            # Update activity_joins collection
            updated_activity_joins = mongodb_client[DBInfo.database][
                CollInfo.activity_joins
            ].update_many(
                {"activity_record_id": {"$in": activity_record_ids_to_remove}},
                {
                    "$set": {
                        "game_lead": None,
                        "position": None,
                        # "payment_method": None,
                        # "payment_status": None,
                        "join_request": None,
                        "waiting": None,
                        "invited": None,
                        "removed": True,
                        "removed_by": "AUTO_CANCEL_CRONJOB",
                        "updatedAt": utils.get_current_datetime_in_utc(),
                    }
                },
            )
            logger.info(
                f"({task_id}) - Updated {updated_activity_joins.modified_count} activity joins that are expired and removed."
            )

            for activity_record_item in activity_record_activity_data:
                # Getting activity details
                activity = mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE[activity_record_item[2]]
                ].find_one({"_id": ObjectId(activity_record_item[1])}, {"title": 1})

                club_info = await get_club_full_info_from_db(id=activity_record_item[0])
                activity_name = activity.get("title") if activity else ""
                start_date = activity_record_item[3]
                start_date = datetime.fromtimestamp(
                    start_date / 1000, pytz.timezone(club_info.get("timezone"))
                ).strftime("%Y-%m-%d")

                club_name = club_info.get("name")
                refund_type = club_info.get("refund_type")

                # Sending mail to each player
                for player_id in activity_record_item[4]:
                    # Getting player info
                    player_info = await get_player_user_info_db(player_id)
                    if player_info:
                        player_email = player_info.get("email")
                        username = player_info.get("name")
                        auto_cancel_mail = await internal.generate_cancelation_mail(
                            player_email=player_email,
                            username=username,
                            activity_name=activity_name,
                            start_date=start_date,
                            club_name=club_name,
                            refund_type=refund_type,
                        )
                        await internal.send_mail(mail=auto_cancel_mail)

        # Update activity records that are expired but have enough players
        if activity_record_ids_to_update:
            updated_activity_records = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].update_many(
                {
                    "_id": {
                        "$in": [
                            ObjectId(item) for item in activity_record_ids_to_update
                        ]
                    },
                    "activity_type": {"$ne": "Match"},
                },
                {"$set": {"expire_at": None}},
            )
            logger.info(
                f"({task_id}) - Updated {updated_activity_records.modified_count} activity records that are expired but have enough players."
            )

        # Delete QT booking
        club_ids = [
            doc["club_id"]
            for doc in expired_trainings_tournaments
            if doc.get("qt_requests") is not None
        ]
        club_info_dict = {
            str(club["_id"]): club["qt_system"]
            for club in list(
                mongodb_client[DBInfo.database][CollInfo.clubs].find(
                    {"_id": {"$in": club_ids}},
                    {"_id": 1, "qt_system": 1},
                )
            )
        }

        # Process each document
        for doc in qt_records_to_remove:
            if doc["qt_requests"] is not None:
                qt_info = club_info_dict.get(str(doc["club_id"]))

                if qt_info is not None:
                    qt_delete_request_cron(
                        qt_info,
                        doc["_id"],
                        doc["court_ids"],
                        doc["activity_id"],
                        doc["activity_type"],
                        update=False,
                    )
        logger.info(
            f"({task_id}) - Cronjob ended - remove_auto_cancelled_training_tournament_activity_records\n"
        )
    except Exception as e:
        utils.raise_non_http_exception(e=e)


def create_send_same_notifications_to_players_cron(
    notifications_list: List[Dict[str, Any]],
) -> None:
    """Create and send same title and body notifications to players with multicast

    Args:
        notifications_list (List[Dict[str, Any]]): List of player dictionaries
    """

    try:
        task_id = uuid.uuid4()
        logger.info(
            f"({task_id}) - Cronjob started - create_send_same_notifications_to_players_cron"
        )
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
            logger.info(
                f"({task_id}) - {response.success_count} messages were sent successfully"
            )

        # Insert notifications to database
        inserted_result = mongodb_client[DBInfo.database][
            CollInfo.notificationchannels
        ].insert_many(notification_insert_list)

        logger.info(
            f"({task_id}) - Inserted {len(inserted_result.inserted_ids)} notifications"
        )
        logger.info(
            f"{task_id} - Cronjob ended - create_send_same_notifications_to_players_cron\n"
        )

    except Exception as e:
        utils.raise_non_http_exception(e=e)


def remove_player_from_match_notification(
    unpaid_activity_joins_docs,
):
    try:
        # Club info
        club_ids: List[str] = []
        club_ids.extend(
            str(unpaid_activity_join["club_id"])
            for unpaid_activity_join in unpaid_activity_joins_docs
        )

        club_info_db = list(
            mongodb_client[DBInfo.database][CollInfo.clubs].find(
                {"_id": {"$in": club_ids}, "removed": {"$ne": True}},
                {"_id": 1, "name": 1, "photo_url": 1, "email": 1, "timezone": 1},
            )
        )
        club_info_dict = {item["_id"]: item for item in club_info_db}

        # Player firebase ids
        player_fire_ids: List[str] = []
        player_fire_ids.extend(
            unpaid_activity_join["player_ids"][0]
            for unpaid_activity_join in unpaid_activity_joins_docs
        )

        # Follower check
        follower_info_db = list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {
                    "$and": [
                        {"club_id": {"$in": club_ids}},
                        {"player_id": {"$in": player_fire_ids}},
                        # {"notification.status": True},
                        {"notification.match_post": True},
                    ]
                },
                {"club_id": 1, "player_id": 1, "notification": 1},
            )
        )
        follower_info_map = {
            follower["player_id"]: follower for follower in follower_info_db
        }

        user_info = list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {
                    "firebaseUID": {"$in": list(follower_info_map.keys())},
                    "fcmToken": {"$nin": ["", None]},
                },
                {
                    "_id": 1,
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
        player_info_map = {str(player["firebaseUID"]): player for player in user_info}
        player_mongo_ids = [player["userId"] for player in user_info]

        # follower global settings for notification
        player_global_settings_db = list(
            mongodb_client[DBInfo.database][CollInfo.notification_settings].find(
                {
                    "userId": {"$in": player_mongo_ids},
                    "allNotifications": True,
                    "newMatchesPosted": True,
                },
                {
                    "userId": 1,
                },
            )
        )
        player_global_settings = [pgsd["userId"] for pgsd in player_global_settings_db]

        player_infos = []
        swedish_player_infos = []
        for unpaid_activity_join in unpaid_activity_joins_docs:
            club_info = club_info_dict[unpaid_activity_join["club_id"]]

            message_dict = {
                "title_en": f"{club_info['name']} removed you from a match.",
                "body_en": "You were removed from the match because you didn't pay on time.",
                "title_sw": f"{club_info['name']} tog bort dig från matchen.",
                "body_sw": "Du togs bort från matchen eftersom du inte betalade i tid.",
            }

            for player in unpaid_activity_join["player_ids"]:
                # When Player does not follow club or has notifications turned off
                if player not in follower_info_map.keys():
                    continue
                player_info = player_info_map[player]

                # Global settings check
                if player_info["userId"] not in player_global_settings:
                    continue
                lang = player_info.get("lang", "en")
                player_info["title"] = message_dict.get(f"title_{lang}", "")
                player_info["body"] = message_dict.get(f"body_{lang}", "")
                player_info["imageUrl"] = club_info["photo_url"]

                player_info["payload"] = {
                    "id": str(unpaid_activity_join["activity_record_id"]),
                    "type": "Game",
                    "email": club_info["email"],
                    "profileType": "club",
                    "club_id": unpaid_activity_join["club_id"],
                }

                if lang == "sw":
                    swedish_player_infos.append(player_info)
                else:
                    player_infos.append(player_info)

        if player_infos != []:
            create_send_same_notifications_to_players_cron(
                notifications_list=player_infos
            )

        if swedish_player_infos != []:
            create_send_same_notifications_to_players_cron(
                notifications_list=swedish_player_infos
            )

    except Exception as e:
        utils.raise_non_http_exception(e=e)


def remove_unpaid_players_from_expired_matches():
    # sourcery skip: extract-duplicate-method, extract-method
    """Remove unpaid players from expired matches"""

    try:
        task_id = uuid.uuid4()
        logger.info(
            f"({task_id}) - Cronjob started - remove_unpaid_players_from_expired_matches"
        )

        # Get all the expired match "activity_records"
        expired_matches_docs = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    # "_id": ObjectId("6551eeadf9ae73b86fb91a57"),  # Testing
                    "activity_type": "Match",
                    "start_datetime": {"$gt": int(time.time() * 1000)},
                    "expire_at": {"$lte": datetime.now(timezone.utc)},
                    "players": {"$size": 4},
                },
                {
                    "_id": 1,
                    "activity_type": 1,
                    "players": 1,
                },
            )
        )
        logger.info(f"({task_id}) - Total expired matches: {len(expired_matches_docs)}")
        assert expired_matches_docs, "No expired matches found"

        expired_activity_record_id_list = [
            expired_match_doc["_id"] for expired_match_doc in expired_matches_docs
        ]

        # create activity_record_id to activity_records doc mapping
        activity_record_id_list = [
            str(expired_match_doc["_id"]) for expired_match_doc in expired_matches_docs
        ]
        logger.info(activity_record_id_list)

        # Get all activity joins for the activity_record_id_list
        activity_joins_docs = list(
            mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                {
                    "activity_record_id": {"$in": activity_record_id_list},
                    "payment_method": "PAY DIRECT",
                    "removed": {"$ne": True},
                },
                {
                    "_id": 1,
                    "club_id": 1,
                    "activity_record_id": 1,
                    "position": 1,
                    "game_lead": 1,
                    "payment_status": 1,
                    "player_ids": 1,
                },
            )
        )

        # separate paid and unpaid player join docs
        paid_activity_joins_docs = []
        unpaid_activity_joins_docs = []

        for activity_join_doc in activity_joins_docs:
            if activity_join_doc["payment_status"] in [
                "PAYMENT_SUCCESS",
                "PAYMENT_HOLD",
            ]:
                paid_activity_joins_docs.append(activity_join_doc)
            else:
                unpaid_activity_joins_docs.append(activity_join_doc)

        logger.info(
            f"({task_id}) - paid_activity_joins_docs: {len(paid_activity_joins_docs)}"
        )
        logger.info(
            f"({task_id}) - unpaid_activity_joins_docs: {len(unpaid_activity_joins_docs)}"
        )

        remove_player_from_match_notification(unpaid_activity_joins_docs)

        if unpaid_activity_joins_docs:
            # remove the unpaid players from activity records
            update_unpaid_activity_records = [
                UpdateOne(
                    {"_id": ObjectId(unpaid_activity_join["activity_record_id"])},
                    {"$pull": {"players": {"$in": unpaid_activity_join["player_ids"]}}},
                )
                for unpaid_activity_join in unpaid_activity_joins_docs
            ]
            logger.info(
                f"({task_id}) - update_unpaid_activity_records {len(update_unpaid_activity_records)}"
            )

            if update_unpaid_activity_records:
                removed_unpaid_activity_records = mongodb_client[DBInfo.database][
                    CollInfo.activity_records
                ].bulk_write(update_unpaid_activity_records, ordered=False)

                logger.info(f"({task_id}) - removed_unpaid_activity_records: ")
                logger.info(removed_unpaid_activity_records.bulk_api_result)

            # remove the unpaid players from activity joins
            update_unpaid_activity_joins = [
                UpdateOne(
                    {"_id": ObjectId(unpaid_activity_join["_id"])},
                    {
                        "$set": {
                            "game_lead": None,
                            "position": None,
                            "join_request": None,
                            "waiting": None,
                            "invited": None,
                            "removed": True,
                        }
                    },
                )
                for unpaid_activity_join in unpaid_activity_joins_docs
            ]
            logger.info(
                f"({task_id}) - update_unpaid_activity_joins {len(update_unpaid_activity_joins)}"
            )

            if update_unpaid_activity_joins:
                removed_unpaid_activity_joins = mongodb_client[DBInfo.database][
                    CollInfo.activity_joins
                ].bulk_write(update_unpaid_activity_joins, ordered=False)

                logger.info(f"({task_id}) - removed_unpaid_activity_joins: ")
                logger.info(removed_unpaid_activity_joins.bulk_api_result)

            if paid_activity_joins_docs:
                # sort the paid players by position in ascending order
                paid_activity_joins_docs.sort(key=lambda x: x["position"])  # type: ignore

                # remove any activity joins with activity records that has a game lead and position = 1
                activity_joins_dict = defaultdict(list)
                for paid_activity_join in paid_activity_joins_docs:
                    activity_joins_dict[
                        paid_activity_join["activity_record_id"]
                    ].append(paid_activity_join)

                activity_joins_dict_dup = activity_joins_dict.copy()

                for (
                    activity_record_id,
                    activity_joins,
                ) in activity_joins_dict_dup.items():
                    if (
                        activity_joins[0]["game_lead"]
                        and activity_joins[0]["position"] == 1
                    ):
                        activity_joins_dict.pop(activity_record_id)

                game_lead_activity_joins = [
                    value[0] for value in activity_joins_dict.values()
                ]

                update_game_lead_activity_joins = [
                    UpdateOne(
                        {"_id": ObjectId(game_lead_activity_join["_id"])},
                        {
                            "$set": {
                                "game_lead": True,
                                "position": 1,
                            }
                        },
                    )
                    for game_lead_activity_join in game_lead_activity_joins
                ]
                logger.info(
                    f"({task_id}) - update_game_lead_activity_joins"
                    + f"{len(update_game_lead_activity_joins)}",
                )

                if update_game_lead_activity_joins:
                    updated_game_lead_activity_joins = mongodb_client[DBInfo.database][
                        CollInfo.activity_joins
                    ].bulk_write(update_game_lead_activity_joins, ordered=False)

                    logger.info(f"({task_id}) - updated_game_lead_activity_joins: ")
                    logger.info(updated_game_lead_activity_joins.bulk_api_result)

        # set expire_at to None for activity records
        update_activity_records = [
            UpdateOne(
                {"_id": expired_match_id},
                {"$set": {"expire_at": None}},
            )
            for expired_match_id in expired_activity_record_id_list
        ]
        logger.info(
            f"({task_id}) - update_activity_records: {len(update_activity_records)}"
        )

        if update_activity_records:
            updated_activity_records = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].bulk_write(update_activity_records, ordered=False)

            logger.info(f"({task_id}) - updated_activity_records ")
            logger.info(updated_activity_records.bulk_api_result)

        logger.info(
            f"({task_id}) - Cronjob ended - remove_unpaid_players_from_expired_matches\n"
        )

    except Exception as e:
        utils.raise_non_http_exception(e=e)


async def refund_unsuccessful_booking_payment():  # sourcery skip: extract-method
    """Refund the payment for unsuccessful booking"""

    try:
        task_id = uuid.uuid4()
        logger.info(
            f"({task_id}) - Cronjob started - refund_unsuccessful_booking_payment"
        )
        # Calculate the timestamp 5 minutes ago
        five_minutes_ago = datetime.now() - timedelta(minutes=5)

        # Get all the unsuccessful booking payments
        payment_docs = list(
            mongodb_client[DBInfo.database][CollInfo.transactions].find(
                {
                    "paymentType": "PAYMENT",
                    "sourceType": "BOOKING",
                    "sourceId": {"$in": [None, ""]},
                    "status": {
                        "$in": [
                            "PAYMENT_SUCCESS",
                            "PAYMENT_HOLD",
                        ]
                    },
                    "amount": {"$gt": 0},
                    "createdAt": {
                        "$lt": five_minutes_ago
                    },  # Exclude documents created in the last 5 minutes
                },
                {
                    "_id": {"$toString": "$_id"},
                    "userId": 1,
                    "sourceId": 1,
                    "sourceType": 1,
                    "creditUsed": 1,
                    "amount": 1,
                    "clubId": 1,
                    "stripePaymentId": 1,
                },
            )
        )
        if not payment_docs:
            raise ValueError(f"({task_id}) - No unsuccessful booking payments found.")

        logger.info(f"({task_id}) - Total invalid payment docs: {len(payment_docs)}")

        # Refund the payment and send notification
        await refund_payment_and_send_notification(
            payment_docs=payment_docs,
            notification_title="Refund for unsuccessful booking",
            notification_body="Your booking was not successful and the amount has been refunded.",
        )

        logger.info(
            f"({task_id}) - Cronjob ended - refund_unsuccessful_booking_payment\n"
        )

    except Exception as e:
        utils.raise_non_http_exception(e=e)


async def update_refund_failed():
    """Update the REFUND_FAILED status"""

    try:
        task_id = uuid.uuid4()
        logger.info(f"({task_id}) - Cronjob started - update_refund_failed")

        # Get the documents that have REFUND_FAILED status
        refund_failed_docs = list(
            mongodb_client[DBInfo.database][CollInfo.transactions].find(
                {"status": "REFUND_FAILED"},
                {
                    "_id": {"$toString": "$_id"},
                    "userId": 1,
                    "sourceId": 1,
                    "sourceType": 1,
                    "creditUsed": 1,
                    "amount": 1,
                    "clubId": 1,
                    "stripePaymentId": 1,
                },
            )
        )
        logger.info(
            f"({task_id}) - Total Refund Failed Docs: {len(refund_failed_docs)}"
        )

        # Refund the payment and send notification
        if refund_failed_docs:
            await refund_payment_and_send_notification(
                payment_docs=refund_failed_docs,
                notification_title="Refund Successful",
                notification_body="Your have received a refund for your booking.",
            )

        logger.info(f"({task_id}) - Cronjob ended - update_refund_failed\n")

    except Exception as e:
        utils.raise_non_http_exception(e=e)


def send_notification_tournament():
    """Send notification Tournament"""

    try:
        task_id = uuid.uuid4()
        logger.info(f"({task_id}) - Cronjob started - send_notification_tournament")

        activity_records = list(
            mongodb_client[DBInfo.database][CollInfo.activity_records].find(
                {
                    "notification_list": {
                        "$in": [
                            "SEND_EXTRA_NOTIFICATION-TOURNAMENT",
                            "SEND_NOTIFICATION-TOURNAMENT",
                        ]
                    }
                }
            )
        )

        for activity_record in activity_records:
            for notification_index in range(len(activity_record["notification_list"])):
                notification_type = activity_record["notification_list"][
                    notification_index
                ]
                if notification_type == "SENT":
                    continue
                else:
                    extra_notification = (
                        notification_type == "SEND_EXTRA_NOTIFICATION-TOURNAMENT"
                    )
                activity_info = mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE[activity_record["activity_type"]]
                ].find_one({"_id": ObjectId(activity_record["activity_id"])})
                assert activity_info is not None, "Could not find activity_info."

                # Extra notification
                # Exclude player that are alredy in the tournament or are in the waiting list and have not been removed.
                exclude_players = []
                if extra_notification:
                    wait_list = list(
                        mongodb_client[DBInfo.database][CollInfo.activity_joins].find(
                            {
                                "activity_record_id": str(activity_record["_id"]),
                                "activity": activity_record["activity_type"],
                                "waiting": True,
                                "removed": {"$ne": True},
                                "join_request": "PENDING",
                            },
                            {"team": 1, "player_ids": 1},
                        )
                    )
                    for item in wait_list:
                        exclude_players.extend(item["player_ids"][:])
                    for item in activity_record["players"]:
                        exclude_players.extend(item)
                # Get all followers of the club
                followers_firebase_ids = mongodb_client[DBInfo.database][
                    CollInfo.followers
                ].find(
                    {
                        "club_id": activity_record["club_id"],
                        "following": True,
                        # "notification.status": True,
                        "notification.tournament_post": True,
                        "player_id": {"$nin": exclude_players},
                    },
                    {"_id": 1, "player_id": 1},
                )
                player_fire_ids = [
                    follower["player_id"] for follower in followers_firebase_ids
                ]
                followers_mongo_ids = list(
                    mongodb_client[DBInfo.database][CollInfo.users].find(
                        {
                            "firebaseUID": {"$in": player_fire_ids},
                            "fcmToken": {"$nin": ["", None]},
                        },
                        {
                            "_id": 1,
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
                player_mongo_ids = {
                    str(follower["_id"]): follower for follower in followers_mongo_ids
                }

                # follower global settings for notification
                player_global_settings_db = list(
                    mongodb_client[DBInfo.database][
                        CollInfo.notification_settings
                    ].find(
                        {
                            "userId": {"$in": list(player_mongo_ids.keys())},
                            "allNotifications": True,
                        },
                        {
                            "userId": 1,
                            "Tournament": "$newTournaments",
                        },
                    )
                )
                player_global_settings = {
                    pgsd["userId"]: pgsd for pgsd in player_global_settings_db
                }

                # TODO make gameType dynamic for badminton and other types of games
                filter_level = mongodb_client[DBInfo.database][
                    CollInfo.gameinterests
                ].find(
                    {
                        "gameType": "padel",
                        "userId": {"$in": list(player_global_settings.keys())},
                        "level.im": {
                            "$gte": activity_info["min_level"],
                            "$lte": activity_info["max_level"],
                        },
                    },
                    {"userId": 1},
                )

                club_info = mongodb_client[DBInfo.database][CollInfo.clubs].find_one(
                    {"_id": activity_record["club_id"]},
                    {"_id": 0, "name": 1, "photo_url": 1, "email": 1, "timezone": 1},
                )
                assert club_info, "Could not find club info."

                utc_datetime = datetime.utcfromtimestamp(
                    activity_record["start_datetime"] / 1000
                ).replace(tzinfo=pytz.UTC)

                localized_datetime = utc_datetime.astimezone(
                    pytz.timezone(club_info["timezone"])
                )

                # Format the datetime as a string
                formatted_datetime = localized_datetime.strftime("%d, %b %Y at %H:%M")

                # Send notification to all players
                player_infos = []
                swedish_player_infos = []
                title = f"{activity_info['title']}"

                for item in filter_level:
                    pgs = player_global_settings[item["userId"]]
                    if not pgs["Tournament"]:
                        continue

                    player_info = player_mongo_ids[item["userId"]]
                    player_info["lang"] = player_info.get("lang", "en")

                    if extra_notification:
                        if player_info["lang"] == "sw":
                            title = f"{activity_info['no_of_players'] - len(activity_record['players'])} platser kvar i {activity_info['title']}"
                        else:
                            title = f"{activity_info['no_of_players'] - len(activity_record['players'])} spots left in {activity_info['title']}"

                    player_info[
                        "title"
                    ] = f"{club_info['name']}: {title} - {formatted_datetime}."
                    player_info["body"] = f"{title} - {formatted_datetime}."
                    player_info["imageUrl"] = club_info["photo_url"]

                    player_info["payload"] = {
                        "id": str(activity_record["_id"]),
                        "type": NOTIFICATION_PAYLOAD_ACTIVITY_TYPE.get(
                            activity_record.get("activity_type")
                        ),
                        "email": club_info["email"],
                        "profileType": "club",
                        "club_id": activity_record["club_id"],
                    }
                    if player_info["lang"] == "sw":
                        swedish_player_infos.append(player_info)
                    else:
                        player_infos.append(player_info)

                if player_infos != []:
                    create_send_same_notifications_to_players_cron(
                        notifications_list=player_infos
                    )
                if swedish_player_infos != []:
                    create_send_same_notifications_to_players_cron(
                        notifications_list=swedish_player_infos
                    )

                activity_record["notification_list"][notification_index] = "SENT"
                mongodb_client[DBInfo.database][CollInfo.activity_records].update_one(
                    {"_id": activity_record["_id"]},
                    {
                        "$set": {
                            "notification_list": activity_record["notification_list"]
                        }
                    },
                )

        logger.info(f"({task_id}) - Cronjob ended - send_notification_tournament\n")
    except Exception as e:
        utils.raise_non_http_exception(e=e)


def send_notification_activity():
    """Send notification Activity"""

    try:
        task_id = uuid.uuid4()
        logger.info(f"({task_id}) - Cronjob started - send_notification_activity")

        or_conditions = []

        months = [
            "JAN",
            "FEB",
            "MAR",
            "APR",
            "MAY",
            "JUN",
            "JUL",
            "AUG",
            "SEP",
            "OCT",
            "NOV",
            "DEC",
        ]
        titles = {
            "Match_en": "Match available for booking.",
            "Training_en": "Training available for booking.",
            "Match_sw": "Öppna matcher tillgängliga för bokning.",
            "Training_sw": "Träningar tillgängliga för bokning.",
        }
        for month in months:
            condition = {f"notification_info.training.{month}": "NOTIFY_ALL_FOLLOWERS"}
            or_conditions.append(condition)
            condition = {f"notification_info.match.{month}": "NOTIFY_ALL_FOLLOWERS"}
            or_conditions.append(condition)

        query = {"$or": or_conditions, "removed": {"$ne": True}}

        club_notification_infos = list(
            mongodb_client[DBInfo.database][CollInfo.clubs].find(
                query,
                {
                    "_id": 1,
                    "name": 1,
                    "photo_url": 1,
                    "email": 1,
                    "timezone": 1,
                    "notification_info": 1,
                },
            )
        )

        for club_info in club_notification_infos:
            for activity_type in ["Training", "Match"]:
                activity_type_lower = activity_type.lower()
                # Get all followers of the club
                followers_firebase_ids = list(
                    mongodb_client[DBInfo.database][CollInfo.followers].find(
                        {
                            "club_id": club_info["_id"],
                            "following": True,
                            # "notification.status": True,
                            f"notification.{activity_type_lower}_post": True,
                        },
                        {"_id": 1, "player_id": 1, "notification": 1},
                    )
                )

                if activity_type_lower not in club_info["notification_info"].keys():
                    continue

                player_fire_ids = []
                for follower in followers_firebase_ids:
                    if follower["notification"][f"{activity_type_lower}_post"] == True:
                        player_fire_ids.append(follower["player_id"])
                followers_mongo_ids = list(
                    mongodb_client[DBInfo.database][CollInfo.users].find(
                        {
                            "firebaseUID": {"$in": player_fire_ids},
                            "fcmToken": {"$nin": ["", None]},
                        },
                        {
                            "_id": 1,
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
                player_mongo_ids = {
                    str(follower["_id"]): follower for follower in followers_mongo_ids
                }

                # follower global settings for notification
                player_global_settings_db = list(
                    mongodb_client[DBInfo.database][
                        CollInfo.notification_settings
                    ].find(
                        {
                            "userId": {"$in": list(player_mongo_ids.keys())},
                            "allNotifications": True,
                        },
                        {
                            "userId": 1,
                            "Match": "$newMatchesPosted",
                            "Training": "$newTrainings",
                        },
                    )
                )
                player_global_settings = {
                    pgsd["userId"]: pgsd for pgsd in player_global_settings_db
                }
                for month in club_info["notification_info"][activity_type_lower].keys():
                    notification_activity = club_info["notification_info"][
                        activity_type_lower
                    ][month]

                    for notification_index in range(len(notification_activity)):
                        notification_type = club_info["notification_info"][
                            activity_type_lower
                        ][month][notification_index]
                        if notification_type == "SENT":
                            continue

                        # utc_datetime = datetime.now()
                        # localized_datetime = utc_datetime.astimezone(
                        #     pytz.timezone(club_info["timezone"])
                        # )

                        # Format the datetime as a string
                        # formatted_datetime = (
                        #     month + ", " + str(localized_datetime.strftime("%Y"))
                        # )

                        # Send notification to all players
                        player_infos = []
                        swedish_player_infos = []
                        for item in player_global_settings.keys():
                            pgs = player_global_settings[item]
                            if not pgs[activity_type]:
                                continue

                            player_info = player_mongo_ids[item]
                            player_info["lang"] = player_info.get("lang", "en")
                            if player_info["lang"] == "sw":
                                player_info[
                                    "body"
                                ] = f"{club_info['name']}: {titles[f'{activity_type}_sw']}"
                            else:
                                player_info[
                                    "body"
                                ] = f"{club_info['name']}: {titles[f'{activity_type}_en']}"

                            player_info["title"] = f"{club_info['name']}."
                            player_info["imageUrl"] = club_info["photo_url"]

                            player_info["payload"] = {
                                "type": "club",
                                "section": activity_type_lower,
                                "email": club_info["email"],
                                "profileType": "club",
                                "club_id": club_info["_id"],
                            }
                            if player_info["lang"] == "sw":
                                swedish_player_infos.append(player_info)
                            else:
                                player_infos.append(player_info)

                        if player_infos != []:
                            create_send_same_notifications_to_players_cron(
                                notifications_list=player_infos
                            )

                        if swedish_player_infos != []:
                            create_send_same_notifications_to_players_cron(
                                notifications_list=swedish_player_infos
                            )

                        club_info["notification_info"][activity_type_lower][month][
                            notification_index
                        ] = "SENT"

            mongodb_client[DBInfo.database][CollInfo.clubs].update_one(
                {"_id": club_info["_id"]},
                {"$set": {"notification_info": club_info["notification_info"]}},
            )

        logger.info(f"({task_id}) - Cronjob ended - send_notification_activity\n")
    except Exception as e:
        utils.raise_non_http_exception(e=e)


# flake8: noqa:C901
def qt_bookings():
    try:
        task_id = uuid.uuid4()
        logger.info(f"({task_id}) - Cronjob started - qt_bookings")

        # Get courts of clubs with INACTIVE qt
        inavtive_qt_clubs = list(
            mongodb_client[DBInfo.database][CollInfo.clubs].find(
                {
                    "qt_system.jwtToken": "INACTIVE",
                    "removed": {"$ne": True},
                },
                {
                    "qt_system.objects": 1,
                },
            )
        )
        courts_to_exclude = []
        for item in inavtive_qt_clubs:
            courts_to_exclude.extend(list(item.get("qt_system")["objects"].keys()))

        collections = [
            "club_bookings",
            "club_matches",
            "club_trainings",
            "club_tournaments",
        ]

        records_for_booking = []
        for item in collections:
            records_for_booking.extend(
                list(
                    mongodb_client[DBInfo.database][item].find(
                        {
                            # "start_datetime": {"$gt": datetime.now(timezone.utc)},
                            "qt_requests": {"$gt": 0, "$lt": 16}
                        },
                        {
                            "_id": 1,
                            "activity": 1,
                            "qt_tasks": 1,
                            "code": 1,
                            "qt_requests": 1,
                            "court_ids": 1,
                        },
                    )
                )
            )

        for record in records_for_booking:
            if record.get("qt_tasks", None) is None:
                mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE[record["activity"]]
                ].update_one(
                    {"_id": record["_id"]},
                    {"$set": {"qt_requests": 0}},
                )
                continue
            if any(item in courts_to_exclude for item in record.get("court_ids")):
                mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE[record["activity"]]
                ].update_one(
                    {"_id": record["_id"]},
                    {"$set": {"qt_requests": 100}},
                )
                continue
            next_activity = False
            for task in record["qt_tasks"]:
                retries = 2

                while retries != 0:
                    logger.info(
                        f"({task_id}) - QT task running for"
                        + record["activity"]
                        + str(record["_id"])
                        + task["action"]
                    )
                    if task["action"] == "CREATE":
                        response = requests.post(
                            task["url"],
                            headers=task["headers"],
                            json=task["payload"],
                            timeout=20,
                        )
                    elif task["action"] == "DELETE":
                        response = requests.delete(
                            task["url"], headers=task["headers"], timeout=20
                        )
                    if response.status_code == 200:
                        task["action"] = "REMOVE"
                        time.sleep(1)
                        retries = 0
                    else:
                        time.sleep(2)
                        retries -= 1
                        if retries == 0:
                            next_activity = True
                if next_activity:
                    break

            not_completed = []
            for task in record["qt_tasks"]:
                if task["action"] == "REMOVE":
                    continue
                else:
                    not_completed.append(task)

            record["qt_tasks"] = not_completed

            if len(record["qt_tasks"]) == 0:
                qt_requests = 0
            else:
                qt_requests = record["qt_requests"] + 1

            if qt_requests == 16:
                mongodb_client[DBInfo.database][CollInfo.activity_records].update_many(
                    {"activity_id": str(record["_id"])},
                    {"$set": {"code": "Contact Club"}},
                )
                mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE[record["activity"]]
                ].update_one(
                    {"_id": record["_id"]},
                    {
                        "$set": {
                            "qt_requests": qt_requests,
                            "qt_tasks": record["qt_tasks"],
                            "code": "Contact Club",
                        }
                    },
                )
            else:
                mongodb_client[DBInfo.database][
                    COLLECTION_ACTIVITY_TYPE[record["activity"]]
                ].update_one(
                    {"_id": record["_id"]},
                    {
                        "$set": {
                            "qt_requests": qt_requests,
                            "qt_tasks": record["qt_tasks"],
                        }
                    },
                )

            continue

        logger.info(f"({task_id}) - Cronjob ended - qt_bookings\n")

    except Exception as e:
        logger.info(f"({task_id}) - {e}")


async def remove_expired_unscheduled_series_game_extra_bookings():
    try:
        task_id = uuid.uuid4()
        logger.info(
            f"({task_id}) - Cronjob started - remove_expired_unscheduled_series_game_extra_bookings"
        )

        # current UTC time
        now = datetime.utcnow()
        # UTC time window in milliseconds to filter club booking records
        start_time = int(now.timestamp() * 1000)
        end_time = int((now + timedelta(hours=336)).timestamp() * 1000)
        club_bookings = list(
            mongodb_client[DBInfo.database][CollInfo.bookings].find(
                {
                    "category": "series game extra",
                    "seasonId": {"$exists": True},
                    "start_datetime": {"$gte": start_time, "$lt": end_time},
                }
            )
        )

        club_qt_info = list(
            mongodb_client[DBInfo.database][CollInfo.clubs].find(
                {"qt_system": {"$exists": True}},
                {"_id": 1, "qt_system": 1},
            )
        )
        qt_club_dict = {item["_id"]: item["qt_system"] for item in club_qt_info}

        booking_ids_to_be_removed = []
        activity_record_ids_to_be_removed = []
        for booking in club_bookings:
            if not booking["seasonId"]:
                logger.warning(f"season id not found booking: {booking['_id']}")
                continue
            season = mongodb_client[DBInfo.database][CollInfo.season].find_one(
                {"_id": ObjectId(booking["seasonId"])}
            )

            if not season or not season["settings"].get(
                "extraBookingScheduledRemovalTime"
            ):
                continue

            # end time to unschedule in milliseconds
            end_time_to_unschedule = int(
                (
                    now
                    + timedelta(
                        hours=season["settings"].get("extraBookingScheduledRemovalTime")
                    )
                ).timestamp()
                * 1000
            )
            if end_time_to_unschedule > booking["start_datetime"]:
                activity_record = mongodb_client[DBInfo.database][
                    CollInfo.activity_records
                ].find_one({"activity_id": str(booking["_id"])})
                series_match = mongodb_client[DBInfo.database][CollInfo.match].find_one(
                    {
                        "bookingId": str(
                            activity_record.get("_id") if activity_record else ""
                        )
                    }
                )
                if not series_match:
                    booking_ids_to_be_removed.append(booking["_id"])
                    if activity_record:
                        activity_record_ids_to_be_removed.append(
                            activity_record.get("_id")
                        )
                        if activity_record["club_id"] in qt_club_dict.keys():
                            qt_delete_request_cron(
                                qt_club_dict[activity_record["club_id"]],
                                str(activity_record["_id"]),
                                activity_record["court_ids"],
                                activity_record["activity_id"],
                                activity_record["activity_type"],
                                update=False,
                            )

        # mongodb_client[DBInfo.database][CollInfo.bookings].delete_many(
        #     {"_id": {"$in": booking_ids_to_be_removed}}
        # )
        mongodb_client[DBInfo.database][CollInfo.activity_records].delete_many(
            {"_id": {"$in": activity_record_ids_to_be_removed}}
        )

        logger.info(
            f"({task_id}) - Cronjob ended - remove_expired_unscheduled_series_game_extra_bookings\n"
        )
    except Exception as e:
        logger.info(f"({task_id}) - {e}")


async def send_reminder_notification_to_teams(
    team_id_list, division_id, season_info, match_id, match_start, match_end
):
    try:
        division_info = await internal.get_division_info_from_db(division_id)
        league_info = await internal.get_league_full_info_from_db(
            division_info.get("leagueId")
        )
        league_name = league_info["name"]
        clubId = league_info.get("clubId")
        club_info = await internal.get_club_info_from_db(clubId)
        timezone_name = await internal.get_club_timezone(league_info.get("clubId"))
        if not timezone_name:
            timezone_name = "UTC"

        utc_datetime = datetime.utcfromtimestamp(match_start / 1000).replace(
            tzinfo=pytz.UTC
        )

        localized_datetime = utc_datetime.astimezone(pytz.timezone(timezone_name))

        # Format the datetime as a string
        formatted_datetime = localized_datetime.strftime("%d, %b %Y at %H:%M")
        team_infos = await internal.get_team_list_by_id(team_id_list)
        admin_ids = [ObjectId(team_info["adminId"]) for team_info in team_infos]
        player_infos = await database.get_players_info_for_notification_by_mongodb_ids(
            player_ids=admin_ids
        )
        if not player_infos:
            return True
        for player_info in player_infos:
            player_info["title"] = player_info["name"]
            player_info[
                "body"
            ] = f"You have a match scheduled at {formatted_datetime} for League Game: {league_name}, {division_info['name']}"
            player_info["imageUrl"] = league_info["profilePic"]

            player_info["payload"] = {
                "type": "series match reminder",
                "clubId": clubId,
                "clubName": club_info.get("name", ""),
                "clubTimeZone": timezone_name if timezone_name else "",
                "country": club_info.get("country", ""),
                "leagueId": division_info.get("leagueId", ""),
                "leagueName": league_info.get("name", ""),
                "divisionId": division_id,
                "divisionName": division_info.get("name", ""),
                "seasonId": division_info.get("seasonId", ""),
                "matchId": match_id if match_id else "",
                "gameType": "padel",
                "timestampStartDatetimeUTC": str(match_start),
                "timestampEndDatetimeUTC": str(match_end),
                "matchType": season_info.get("matchType", ""),
                "imageUrl": league_info.get("profilePic", ""),
            }
        await database.create_send_same_notifications_to_players_series_game(
            notifications_list=player_infos
        )
        return True
    except Exception:
        return False


async def send_reminder_notification_fo_series_match():
    try:
        task_id = uuid.uuid4()
        logger.info(
            f"({task_id}) - Cronjob started - send_reminder_notification_fo_series_match"
        )

        # current UTC time
        now = datetime.utcnow()
        # UTC time window in milliseconds to filter club booking records
        start_time = int(now.timestamp() * 1000)
        end_time = int((now + timedelta(hours=100)).timestamp() * 1000)
        series_matches = list(
            mongodb_client[DBInfo.database][CollInfo.match].find(
                {
                    "bookingId": {"$ne": ""},
                    "startDatetime": {"$gte": start_time, "$lt": end_time},
                    "notify": False,
                }
            )
        )
        for series_match in series_matches:
            match_id = str(series_match.get("_id"))
            activity_records_id = series_match["bookingId"]
            activity_record = mongodb_client[DBInfo.database][
                CollInfo.activity_records
            ].find_one({"_id": ObjectId(activity_records_id)})
            if activity_record:
                booking_info = mongodb_client[DBInfo.database][
                    CollInfo.bookings
                ].find_one({"_id": ObjectId(activity_record["activity_id"])})
                if not booking_info:
                    continue
                category = booking_info.get("category")
                season_id = None
                if category == "series game ordinary":
                    division_id = booking_info.get("divisionId")
                    if division_id:
                        division_info = mongodb_client[DBInfo.database][
                            CollInfo.division
                        ].find_one({"_id": ObjectId(division_id)})
                        if division_info:
                            season_id = division_info.get("seasonId")
                if category == "series game extra":
                    season_id = booking_info.get("seasonId")
                if not season_id:
                    continue
                season = mongodb_client[DBInfo.database][CollInfo.season].find_one(
                    {"_id": ObjectId(season_id)}
                )
                if not season or not season["settings"].get("matchReminder"):
                    continue

                # end time to unschedule in milliseconds
                end_time_to_reminder = int(
                    (
                        now + timedelta(hours=season["settings"].get("matchReminder"))
                    ).timestamp()
                    * 1000
                )
                division_id = series_match["divisionId"]
                if end_time_to_reminder > series_match["startDatetime"]:
                    teams = series_match["teams"]
                    if teams:
                        team_id_list = [team["teamId"] for team in teams]
                        notify = await send_reminder_notification_to_teams(
                            team_id_list,
                            division_id,
                            season,
                            match_id,
                            series_match["startDatetime"],
                            series_match["endDatetime"],
                        )
                        if notify:
                            update_date = {"notify": True}
                            await internal.update_match_info(match_id, update_date)

        logger.info(
            f"({task_id}) - Cronjob ended - send_reminder_notification_fo_series_match\n"
        )
    except Exception as e:
        logger.info(f"({task_id}) - {e}")


async def periodic_task():
    task_id = uuid.uuid4()
    datetime_now = datetime.now(timezone.utc)
    logger.info(f"({task_id}) - Cronjob started - periodic_task")
    t1 = time.time()
    logger.info(f"({task_id}) - Periodic task started at: {datetime_now}")

    # Deducting the expired credits of player
    await deduct_expired_credits_from_player()

    # Remove expired training and tournament activity records and refund players
    await remove_auto_cancelled_training_tournament_match_activity_records()

    # Remove expired match players who have not paid
    # remove_unpaid_players_from_expired_matches()

    # Refund invalid sourceId transactions
    await refund_unsuccessful_booking_payment()

    # Reattempt to refund if refund status is failed.
    # update_refund_failed()

    # Send notifications for activities and tournaments
    send_notification_tournament()
    send_notification_activity()

    time_taken = time.time() - t1
    logger.info(f"({task_id}) - Periodic task ended at: {datetime_now}")
    logger.info(f"({task_id}) - Time taken: {time_taken} seconds")
    logger.info(f"({task_id}) - Cronjob ended - periodic_task\n")


async def qt_task():
    task_id = uuid.uuid4()
    datetime_now = datetime.now(timezone.utc)
    logger.info(f"({task_id}) - Cronjob started - qt_task")
    t1 = time.time()
    logger.info(f"({task_id}) - QT task started at: {datetime_now}")

    # TODO Add QT request retries
    qt_bookings()
    time_taken = time.time() - t1
    logger.info(f"({task_id}) - QT task ended at: {datetime_now}")
    logger.info(f"({task_id}) - Time taken: {time_taken} seconds")
    logger.info(f"({task_id}) - Cronjob ended - qt_task\n")
