from typing import Any, Dict, List

import utils
from CONSTANTS import CollInfo, DBInfo

from ..mongo_connect import mongodb_client


async def search_club_data_from_db(
    club_id: str, query_filter: str, limit: int = 5, skip: int = 0
):
    membership_pipeline: List[Dict[str, Any]] = [
        {
            "$match": {
                "name": {"$regex": query_filter, "$options": "i"},
                "club_id": club_id,
                "removed": {"$ne": True},
            }
        },
        {"$sort": {"name": 1}},
        {"$skip": skip},
        {"$limit": limit},
        {
            "$project": {
                "_id": {"$toString": "$_id"},
                "name": 1,
                "type": 1,
                "sub_type": 1,
                "price": 1,
                "club_id": 1,
                "created_by": 1,
                "managed_by": 1,
                "start_date": 1,
                "end_date": 1,
                "information": 1,
                "discount": 1,
                "discount_validity": 1,
                "sports": 1,
            }
        },
    ]

    discount_pipeline: List[Dict[str, Any]] = [
        {
            "$match": {
                "name": {"$regex": query_filter, "$options": "i"},
                "club_id": club_id,
                "removed": {"$ne": True},
            }
        },
        {"$sort": {"name": 1}},
        {"$skip": skip},
        {"$limit": limit},
        {
            "$project": {
                "_id": {"$toString": "$_id"},
                "name": 1,
                "code": 1,
                "club_id": 1,
                "start_date": 1,
                "end_date": 1,
                "status": 1,
                "amount_in_percentage": 1,
                "used": 1,
                "valid_for": 1,
                "use_limit": 1,
            }
        },
    ]
    communities_pipeline: List[Dict[str, Any]] = [
        {
            "$match": {
                "name": {"$regex": query_filter, "$options": "i"},
                "center.centerId": club_id,
            }
        },
        {"$sort": {"name": 1}},
        {"$skip": skip},
        {"$limit": limit},
        {
            "$project": {
                "_id": {"$toString": "$_id"},
                "name": 1,
                "description": 1,
                "center": 1,
                "loc": 1,
                "groupLocation": 1,
                "groupType": 1,
                "backgroundImage": 1,
                "groupTopic": 1,
                "gameType": 1,
                "members": 1,
                "invites": 1,
                "requests": 1,
                "categories": 1,
                "posts": 1,
                "createdAt": 1,
                "updatedAt": 1,
                "__v": 1,
            }
        },
    ]
    credit_packages_pipeline: List[Dict[str, Any]] = [
        {
            "$match": {
                "title": {"$regex": query_filter, "$options": "i"},
                "club_id": club_id,
                "removed": {"$ne": True},
            }
        },
        {"$sort": {"title": 1}},
        {"$skip": skip},
        {"$limit": limit},
        {
            "$project": {
                "_id": {"$toString": "$_id"},
                "title": 1,
                "period": 1,
                "information": 1,
                "usp": 1,
                "price": 1,
                "credit": 1,
                "club_id": 1,
                "removed": 1,
            }
        },
    ]

    coaches_pipeline: List[Dict[str, Any]] = [
        {
            "$match": {
                "name": {"$regex": query_filter, "$options": "i"},
                "club_id": club_id,
                "removed": {"$ne": True},
            }
        },
        {"$sort": {"name": 1}},
        {"$skip": skip},
        {"$limit": limit},
        {
            "$project": {
                "_id": {"$toString": "$_id"},
                "name": 1,
                "club_id": 1,
                "info": 1,
                "photo_url": 1,
            }
        },
    ]

    try:
        membership = list(
            mongodb_client[DBInfo.database][CollInfo.memberships].aggregate(
                membership_pipeline
            )
        )
        discount = list(
            mongodb_client[DBInfo.database][CollInfo.discounts].aggregate(
                discount_pipeline
            )
        )
        communities = list(
            mongodb_client[DBInfo.database][CollInfo.communities].aggregate(
                communities_pipeline
            )
        )
        credit_packages = list(
            mongodb_client[DBInfo.database][CollInfo.club_credit_packages].aggregate(
                credit_packages_pipeline
            )
        )
        coaches = list(
            mongodb_client[DBInfo.database][CollInfo.coaches].aggregate(
                coaches_pipeline
            )
        )
        # print(list(result)[0])
        return {
            "memberships": membership,
            "credit_packages": credit_packages,
            "communities": communities,
            "coaches": coaches,
            "discount_codes": discount,
        }
    except Exception as e:
        utils.raise_exception(e=e)
