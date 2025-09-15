from datetime import datetime
from typing import Any, Dict, List, Optional

from bson import Decimal128

import utils
from CONSTANTS import COLLECTION_ACTIVITY_TYPE, CollInfo, DBInfo
from external_endpoint import generate_access_code, qt_post_request, qt_system_check
from schemas import NewActivity

from .mongo_connect import mongodb_client


async def insert_activity_with_session_db(
    activity_info: Dict[str, Any], activity_type: str, session=None
):
    """Insert one activity and with in a session

    Args:
        activity_info (dict): activity record info
        activity_type (str): activity type
        session (ClientSession): mongodb session

    Returns:
        PyMongo InsertOneResult
    """
    try:
        return mongodb_client[DBInfo.database][
            COLLECTION_ACTIVITY_TYPE[activity_type]
        ].insert_one(
            activity_info,
            session=session,
        )

    except Exception as e:
        if session:
            session.abort_transaction()
        utils.raise_exception(e=e)


async def insert_activity_record_with_session_and_overlap_check_db(
    activity_record_info: Dict[str, Any], club_id: str, session=None
):
    """Insert one activity record by replace_one and session to avoid overlaps

    Args:
        activity_record_info (dict): activity record info
        session (ClientSession): mongodb session

    Returns:
        PyMongo ReplaceOneResult
    """

    try:
        activity_record = mongodb_client[DBInfo.database][
            CollInfo.activity_records
        ].replace_one(
            {
                "club_id": club_id,
                "court_ids": {"$in": activity_record_info["court_ids"]},
                "$or": [
                    {
                        "start_datetime": {"$lt": activity_record_info["end_datetime"]},
                        "end_datetime": {"$gt": activity_record_info["start_datetime"]},
                    },
                    {
                        "start_datetime": {
                            "$lt": activity_record_info["start_datetime"]
                        },
                        "end_datetime": {"$gt": activity_record_info["end_datetime"]},
                    },
                    {
                        "start_datetime": activity_record_info["start_datetime"],
                        "end_datetime": {"$gt": activity_record_info["end_datetime"]},
                    },
                    {
                        "start_datetime": {
                            "$lt": activity_record_info["start_datetime"]
                        },
                        "end_datetime": activity_record_info["end_datetime"],
                    },
                ],
            },
            activity_record_info,
            upsert=True,
            session=session,
        )

        assert activity_record.matched_count == 0, "Time overlap with other activities."
        return activity_record

    except Exception as e:
        if session:
            session.abort_transaction()
        utils.raise_exception(e=e)


async def insert_activity_and_activity_record_checking_overlap(
    activity_info: Dict[str, Any],
    club_id: str,
    expire_at: Optional[datetime] = None,
    players: Optional[List[str]] = None,
):
    """Insert one activity and activity record by replace_one and session to avoid overlaps

    Args:
        activity_info (dict): activity info from request_body

    Returns:
        str: activity record id
    """
    # QT system
    access_code = None
    enable_qt = True
    qt_info = await qt_system_check(club_id)
    qt_court = False
    for item in activity_info["court_ids"]:
        if qt_info is not None and item in qt_info["objects"].keys():
            qt_court = True
    if qt_info is not None and qt_court:
        access_code = (
            activity_info.get("code")
            if activity_info.get("code", None) is not None
            else await generate_access_code()
        )

        activity_info["code"] = access_code
        activity_info["qt_requests"] = 1
        activity_info["qt_tasks"] = []
        qt_info["access_code"] = access_code
    else:
        enable_qt = False

    # convert to Decimal128
    if activity_info.get("individual_amount", None) is not None:
        activity_info["individual_amount"] = Decimal128(
            activity_info["individual_amount"]
        )
    if activity_info.get("amount", None) is not None:
        activity_info["amount"] = Decimal128(activity_info["amount"])

    with mongodb_client.start_session() as session:
        with session.start_transaction():
            # create activity
            activity = await insert_activity_with_session_db(
                activity_info, activity_info["activity"], session
            )

            try:
                assert activity.acknowledged, "activity insert failed in db"

                # changing activity_info to activity_record schema
                activity_info = NewActivity(
                    **activity_info,
                    club_id=club_id,
                    activity_id=str(activity.inserted_id),
                    activity_type=activity_info["activity"],
                    end_datetime=activity_info["stop_datetime"],
                    expire_at=expire_at,
                    players=players or [],
                ).dict()

            except Exception as e:
                session.abort_transaction()
                utils.raise_exception(e=e)

            # create activity record
            activity_record = (
                await insert_activity_record_with_session_and_overlap_check_db(
                    activity_info, club_id, session
                )
            )

    if enable_qt and activity_record.acknowledged:
        await qt_post_request(
            qt_info,
            activity_record.upserted_id,
            activity_info["court_ids"],
            activity_info["start_datetime"] / 1000,
            activity_info["end_datetime"] / 1000,
            instant=True,
        )

    return (
        (activity_record, activity, access_code)
        if activity_record.acknowledged
        else (None, None, None)
    )


# "$or": [
#         # Check Partial Overlap with new document
#         {
#         "start_datetime": {
#             "$gt": activity_record_info["start_datetime"],
#             "$lt": activity_record_info["end_datetime"],
#         }
#         },
#         {
#         "end_datetime": {
#             "$gt": activity_record_info["start_datetime"],
#             "$lt": activity_record_info["end_datetime"],
#         }
#         },
#         # Check Full Overlap with new document
#         {
#         "start_datetime": {
#             "$gte": activity_record_info["start_datetime"]
#         },
#         "end_datetime": {
#             "$lte": activity_record_info["end_datetime"]
#         },
#         },
#         # Check Contained Overlap with new document
#         {
#         "start_datetime": {
#             "$lt": activity_record_info["start_datetime"]
#         },
#         "end_datetime": {
#             "$gt": activity_record_info["end_datetime"]
#         },
#         },
#     ],
