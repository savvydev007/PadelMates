from typing import Any, Dict, List, Optional

from pymongo import DESCENDING

import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def get_all_news_from_db(
    limit: Optional[int] = None, skip: Optional[int] = None, type: Optional[str] = None
):
    """Get all news of a club from the database.

    Args:


    Returns:
        List: A list of Coach documents of a club from the database.
    """

    try:
        filter: Dict[str, Any] = {"removed": {"$ne": True}}
        if type:
            filter["type"] = type
        pipeline: List[Dict[str, Any]] = [
            {"$match": filter},
            {
                "$project": {
                    "_id": {"$toString": "$_id"},
                    "title": 1,
                    "content": 1,
                    "imageUrl": 1,
                    "type": 1,
                    "createdAt": 1,
                    "updatedAt": 1,
                }
            },
            {"$sort": {"createdAt": DESCENDING}},
        ]
        if skip:
            pipeline.append({"$skip": skip})
        if limit:
            pipeline.append({"$limit": limit})

        return list(mongodb_client[DBInfo.database][CollInfo.news].aggregate(pipeline))
    except Exception as e:
        utils.raise_exception(e=e)
