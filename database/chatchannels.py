from typing import Any, Dict, List

from bson.objectid import ObjectId

import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


async def update_chatchannel_player_infos_db(
    activity_record_id: str, chat_player_infos: List[Dict[str, str]]
):
    """Insert player info to chatchannel in participants list

    Args:
        activity_record_id (str): activity record id
        player_info (Dict[str, str]): player info

    Returns:
        pymongo.results.UpdateResult: pymongo update result
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.chatchannels].update_one(
            {"_id": ObjectId(activity_record_id)},
            {
                "$addToSet": {"participants": {"$each": chat_player_infos}},
            },
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def create_chatchannel_doc_db(chatchannels_doc: Dict[str, Any]):
    """Insert player info to chatchannel in participants list

    Args:
        activity_record_id (str): activity record id
        player_info (Dict[str, str]): player info

    Returns:
        pymongo.results.UpdateResult: pymongo update result
    """
    from schemas import ChatChannel

    try:
        chatchannels_doc = ChatChannel(**chatchannels_doc).dict(by_alias=True)

        return mongodb_client[DBInfo.database][CollInfo.chatchannels].insert_one(
            chatchannels_doc
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def create_multiple_chatchannel_docs_db(chatchannels_docs: List[Dict[str, str]]):
    """Insert player info to chatchannel in participants list

    Args:
        activity_record_id (str): activity record id
        player_info (Dict[str, str]): player info

    Returns:
        pymongo.results.UpdateResult: pymongo update result
    """
    from schemas import ChatChannel

    try:
        chatchannels_docs = [
            ChatChannel(**chatchannels_doc).dict(by_alias=True)
            for chatchannels_doc in chatchannels_docs
        ]

        return mongodb_client[DBInfo.database][CollInfo.chatchannels].insert_many(
            chatchannels_docs
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_chat_channels_info_db(id: str):
    """
    Retrieve information about a chat channel from the database.

    Parameters:
    - id (str): The unique identifier of the chat channel.

    Returns:
    dict or None: A dictionary containing information about the chat channel or None.
    """

    try:
        chat_channel = mongodb_client[DBInfo.database][CollInfo.chatchannels].find_one(
            {"_id": ObjectId(id)}
        )
        return chat_channel

    except Exception as e:
        utils.raise_exception(e=e)


async def get_chat_channels_info_from_ids_db(ids: List[ObjectId]):
    """
    Retrieve information about a chat channel from the database.

    Parameters:
    - ids List[str]: List of the unique identifier of the chat channel.

    Returns:
    List: A list of dictionaries containing information about the chat channel or [].
    """

    try:
        chat_channels = list(
            mongodb_client[DBInfo.database][CollInfo.chatchannels].find(
                {"_id": {"$in": ids}}
            )
        )
        return chat_channels

    except Exception as e:
        utils.raise_exception(e=e)


async def create_multiple_chat_channel_members_doc_db(
    chat_channel_members_docs: List[Dict[str, Any]]
):
    """
    Inserts multiple chat channel members documents into the MongoDB database.

    Parameters:
    - chat_channel_members_docs (List[Dict[str, Any]]): A list of dictionaries containing chat channel
      members information. Each dictionary should match the structure defined in the ChatChannelMembers schema.

    Returns:
    - pymongo.results.InsertManyResult: The result of the insert operation.

    Raises:
    - Exception: If an error occurs during the insertion process, it is caught, and an exception is raised.

    Note:
    - The input documents are converted into instances of the ChatChannelMembers schema before insertion.
    - The 'by_alias=True' argument is used to handle any alias mappings defined in the schema.
    - The MongoDB client is assumed to be available as 'mongodb_client'.
    - The database and collection information is assumed to be available as 'DBInfo.database' and
      'CollInfo.chatChannelMembers' respectively.
    - In case of an exception, the 'utils.raise_exception' function is called with the caught exception 'e'.
    """

    from schemas import ChatChannelMembers

    try:
        # Convert each input document into a ChatChannelMembers instance and extract its dictionary representation
        chat_channel_members_docs = [
            ChatChannelMembers(**chat_channel_member_doc).dict(by_alias=True)
            for chat_channel_member_doc in chat_channel_members_docs
        ]

        # Insert and return the prepared documents into the MongoDB collection
        return mongodb_client[DBInfo.database][CollInfo.chatChannelMembers].insert_many(
            chat_channel_members_docs
        )

    except Exception as e:
        utils.raise_exception(e=e)
