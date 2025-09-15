from typing import Any, Dict, List, Optional

import utils
from CONSTANTS import (
    EVENT_LOG_SEARCH_KEYS,
    EVENT_LOG_SUP_TYPE_TO_FIELD,
    CollInfo,
    DBInfo,
)
from schemas import ClubEventLogsSchema

from .mongo_connect import mongodb_client


def get_all_event_logs_for_club_id_db(club_id: str, limit: int = 0, skip: int = 0):
    """
    Retrieve all event logs for a given club ID from the MongoDB database.

    Parameters:
    - club_id (str): The ID of the club for which event logs are to be retrieved.

    Returns:
    - list: A list of event logs for the specified club ID.
    """

    try:
        return list(
            mongodb_client[DBInfo.database][CollInfo.event_logs]
            .find({"club_id": club_id})
            .skip(skip)
            .limit(limit)
            .sort("createdAt", -1)
        )

    except Exception as e:
        utils.raise_exception(e=e)


def get_event_logs_by_types_db(
    club_id: str,
    event_type_id: str,
    event_type: str,
    limit: int = 0,
    skip: int = 0,
):
    """
    Retrieve all event logs for a given club ID and types from the MongoDB database.

    Parameters:
    - club_id (str): The ID of the club for which event logs are to be retrieved.
    - event_type_id (str): The ID of the event type for which event logs are to be retrieved.
    - event_type (str): The type of the event for which event logs are to be retrieved.
    - limit (int): The maximum number of event logs to be retrieved. Defaults to 0.
    - skip (int): The number of event logs to be skipped. Defaults to 0.

    Returns:
    - list: A list of event logs for the specified club ID.
    """

    try:
        filters: Dict[str, Any] = {"club_id": club_id}
        if event_type == "ACTIVITY":
            filters.update(
                {
                    "$or": [
                        {"activity_record_id": event_type_id},
                        {"source_id": event_type_id},
                    ]
                }
            )
        elif event_type == "PLAYER":
            filters["user_mongo_id"] = event_type_id

        return list(
            mongodb_client[DBInfo.database][CollInfo.event_logs]
            .find(filters)
            .skip(skip)
            .limit(limit)
            .sort("createdAt", -1)
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def create_event_logs_db(event_logs_doc):
    """
    Inserts a new event log document into the MongoDB database.

    Parameters:
    - event_logs_doc (Dict[str, Any]): A dictionary containing the event log information.
      It should follow the structure defined by ClubEventLogsSchema.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.event_logs].insert_one(
            event_logs_doc
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def create_multiple_event_logs_db(event_logs_docs, session=None):
    """
    Inserts a new event log document into the MongoDB database.

    Parameters:
    - event_logs_doc (List[Dict[str, Any]]): A dictionary containing the event log information.
      It should follow the structure defined by ClubEventLogsSchema.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.event_logs].insert_many(
            event_logs_docs, session=session
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_event_logs_from_query_db(
    club_id: str,
    search_key: Optional[EVENT_LOG_SEARCH_KEYS] = None,
    search_value: Optional[str] = None,
    limit: int = 0,
    skip: int = 0,
):
    """
    Retrieve event logs from MongoDB based on specified query parameters.

    Args:
        club_id (str): The ID of the club for which event logs are retrieved.
        search_key (str): EVENT_LOG_SEARCH_KEYS.
        search_value (str): The value to search for within various fields.
        limit (int): The maximum number of documents to retrieve (default is 0, meaning no limit).
        skip (int): The number of documents to skip before starting to return documents (default is 0).

    Returns:
        List[dict]: List of event logs matching the specified query parameters.

    Example:
        event_logs = await get_event_logs_from_query_db(
            club_id='5f0c0d4d0f5e4d0b8f6b8b4f',
            search_key='user_email',
            search_value='hamzaclub@gmail.com',
            limit=10,
            skip=0
        )
    """

    try:
        aggregate_pipeline: List[Dict[str, Any]] = []

        if search_key in [
            "source_id",
            "user_firebase_id",
            "user_mongo_id",
            "user_phone",
            "impacted_users_detail.user_firebase_id",
            "impacted_users_detail.user_mongo_id",
            "impacted_users_detail.user_phone",
        ]:
            aggregate_pipeline.append(
                {"$match": {"club_id": club_id, search_key: search_value}}
            )
            aggregate_pipeline.append({"$sort": {"createdAt": -1}})

        elif search_key in [
            "source_title",
            "user_email",
            "user_name",
            "impacted_users_detail.user_email",
            "impacted_users_detail.user_name",
        ]:
            aggregate_pipeline.append(
                {
                    "$search": {
                        "index": "event_log_search",
                        "autocomplete": {
                            "path": search_key,
                            "query": search_value,
                        },
                    },
                }
            )
            aggregate_pipeline.append({"$match": {"club_id": club_id}})
            aggregate_pipeline.append(
                {"$addFields": {"score": {"$meta": "searchScore"}}}
            )
            aggregate_pipeline.append({"$sort": {"createdAt": -1, "score": -1}})

        else:
            aggregate_pipeline.append({"$match": {"club_id": club_id}})
            aggregate_pipeline.append({"$sort": {"createdAt": -1}})

        if skip > 0:
            aggregate_pipeline.append({"$skip": skip})

        if limit > 0:
            aggregate_pipeline.append({"$limit": limit})

        return list(
            mongodb_client[DBInfo.database][CollInfo.event_logs].aggregate(
                aggregate_pipeline
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)
