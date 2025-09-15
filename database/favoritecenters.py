from typing import Dict, List

from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def get_all_favorite_centers_of_user(mongodb_id: str) -> List[Dict]:
    """Get all favorite centers of a user."""
    favorite_centers = list(
        mongodb_client[DBInfo.database][CollInfo.favoritecenters].find(
            {"userId": mongodb_id},
            {"_id": 0, "location_id": "$centerId", "location_name": "$centerName"},
        )
    )

    return favorite_centers
