from typing import Any, Dict, List

import utils
from CONSTANTS import CollInfo, DBInfo

from ..mongo_connect import mongodb_client


async def search_player_by_name(
    club_id: str, query_filter: str, limit: int = 5, skip: int = 0
):
    pipeline: List[Dict[str, Any]] = [
        {"$match": {"club_id": club_id}},
        {
            "$lookup": {
                "from": "users",
                "localField": "player_id",
                "foreignField": "firebaseUID",
                "as": "user",
            }
        },
        {"$unwind": "$user"},
        {
            "$project": {
                "follower_id": {"$toString": "$_id"},
                "user._id": {"$toString": "$user._id"},
                "user.firebaseUID": 1,
                "user.name": 1,
                "user.email": 1,
                "user.profilePic": 1,
                "user.gender": 1,
                "user.onboarded": 1,
                "user.isExistingUser": 1,
                "user.isCoach": 1,
                "user.pro": 1,
                "user.ageRange": 1,
                "user.facebookLink": 1,
                "user.instagramLink": 1,
                "user.aboutMe": 1,
                "user.profilePicOld": 1,
                "user.profilePicThumb": 1,
                "user.removed": 1,
                "user.hidden": 1,
                "user.activated": 1,
                "user.verified": 1,
            }
        },
        {
            "$match": {
                "user.name": {"$regex": query_filter, "$options": "i"},
                "user.activated": {"$ne": False},
            }
        },
        {"$sort": {"user.name": 1}},
        {"$skip": skip},
        {"$limit": limit},
    ]
    try:
        result = mongodb_client[DBInfo.database][CollInfo.followers].aggregate(pipeline)
        player_list = []
        for r in result:
            user = r["user"]
            user["follower_id"] = r["follower_id"]
            player_list.append(user)
        return player_list
    except Exception as e:
        utils.raise_exception(e=e)
