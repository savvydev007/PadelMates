from typing import Any, Dict, List, Optional

from bson.objectid import ObjectId
from pymongo import errors

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def add_a_template(request_body: Dict):
    """Add a template

    Args:
        request_body: Dict

    Returns:
        mongodc doc
    """
    try:
        request_body["removed"] = False
        return mongodb_client[DBInfo.database][CollInfo.templates].insert_one(
            request_body
        )

    except errors.DuplicateKeyError as e:
        utils.raise_exception(
            e=e, message="Please provide a name you have not used before."
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_templates(
    club_id, activity_type: Optional[str] = None, limit: int = 0, skip: int = 0
):
    """Get all templates. Provide activity type for filter.

    Args:
        club_id: str
        activity_type: str/None
        limit: int
        skip: 0

    Returns:
        mongodc doc
    """
    try:
        match_filter = {
            "$match": {
                "club_id": club_id,
                "removed": False,
            }
        }
        if activity_type is not None:
            match_filter["$match"]["activity_info.activity"] = activity_type

        skip_filter = {"$skip": skip}
        limit_filter = {"$limit": limit}
        project_filter = {
            "$project": {
                "_id": 0,
                "template_id": {"$toString": "$_id"},
                "club_id": 1,
                "name": 1,
                "activity_info": 1,
            }
        }
        aggregate_pipeline: List[Dict[str, Any]] = []
        aggregate_pipeline.append(match_filter)
        if skip > 0:
            aggregate_pipeline.append(skip_filter)

        if limit > 0:
            aggregate_pipeline.append(limit_filter)

        aggregate_pipeline.append(project_filter)
        return list(
            mongodb_client[DBInfo.database][CollInfo.templates].aggregate(
                aggregate_pipeline
            )
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def delete_a_template(template_id: str, club_id: str):
    """Delete a template

    Args:
        template_id: str
        club_id: str

    Returns:
        mongodc doc
    """
    try:
        return mongodb_client[DBInfo.database][CollInfo.templates].update_one(
            {"_id": ObjectId(template_id), "club_id": club_id, "removed": False},
            {"$set": {"removed": True}},
        )
    except Exception as e:
        utils.raise_exception(e=e)


# async def get_all_template_names(club_id, activity_type: Optional[str] = None):
#     """Get all templates. Provide activity type for filter.

#     Args:
#         club_id: str
#         activity_type: str/None

#     Returns:
#         mongodc doc
#     """
#     try:
#         find_filter = {
#             "club_id": club_id,
#         }
#         if activity_type is not None:
#             find_filter['activity_info.activity'] = activity_type

#         get_filter = {
#             "_id": 0,
#             "name": 1,
#         }
#         return list(mongodb_client[DBInfo.database][
#             CollInfo.templates
#         ].find(find_filter, get_filter))

#     except Exception as e:
#         utils.raise_exception(e=e)


# async def get_one_template(club_id: str, name: str):
#     """Get all templates. Provide activity type for filter.

#     Args:
#         club_id: str
#         name: str

#     Returns:
#         mongodc doc
#     """
#     try:
#         find_filter = {"unique_name": f"{club_id}_{name}"}
#         get_filter = {
#             "_id": 0,
#             "activity_info": 1,
#         }
#         return mongodb_client[DBInfo.database][
#             CollInfo.templates
#         ].find_one(find_filter, get_filter)

#     except Exception as e:
#         utils.raise_exception(e=e)
