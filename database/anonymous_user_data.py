from pymongo.results import InsertOneResult

import schemas
import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def insert_new_anonymous_user_data_db(
    anonymous_user_data_info: schemas.AnonymousUser,
) -> InsertOneResult:
    """Inserts a new anonymous user into the database

    Args:
        request_body (dict): User data provided by the user

    Raises:
        HTTPException: 400 if any error occurs

    Returns:
        InsertOneResult: Result of the insertion
    """

    try:
        anonymous_user_data_info_dict = anonymous_user_data_info.dict(
            exclude_none=True, by_alias=True
        )
        inserted_anonymous_user_data = mongodb_client[DBInfo.database][
            CollInfo.anonymous_user_data
        ].insert_one(anonymous_user_data_info_dict)

    except Exception as e:
        utils.raise_exception(e=e)

    return inserted_anonymous_user_data
