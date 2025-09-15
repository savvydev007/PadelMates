import time
from typing import Any, Dict, List, Optional

from pymongo import ReturnDocument
from sendgrid import From, Mail, Personalization, SendGridAPIClient, Substitution, To

import database
import internal
import schemas
import utils
from configs import config_loader
from CONSTANTS import CollInfo, DBInfo
from database import get_players_email, mongodb_client
from log import logger


async def get_player_info_of_followers(
    club_ids: List[str],  # Accept a list of club IDs
    membership_id: Optional[str] = None,
    include_members: bool = False,
    limit: int = 0,
    skip: int = 0,
):
    try:
        # Get followers of given club_ids
        filters: Dict[str, Any] = {
            "club_id": {"$in": club_ids}
        }  # Use $in to match any club ID in the list

        if not include_members:
            filters["following"] = True
            filters["$or"] = [{"memberships": None}, {"memberships": {"$size": 0}}]
        else:
            filters["following"] = True
            # filters["$and"] = [
            # {"memberships": {"$ne": None}},
            # {"memberships": {"$exists": True}},
            # {"$expr": {"$gt": [{"$size": "$memberships"}, 0]}},
            # ]
            if membership_id is not None:
                filters["memberships.membership_id"] = {"$ne": membership_id}

        total_followers = await database.get_filtered_follower_count(filters)
        followers = await database.get_filtered_followers(filters, limit, skip)

        for follower_item in followers:
            memberships = []
            for membership in follower_item.get("memberships", []):
                current_time_ms = time.time() * 1000

                start_datetime = membership.get("start_datetime")
                end_datetime = membership.get("end_datetime")
                if start_datetime and start_datetime <= current_time_ms:
                    if end_datetime and current_time_ms <= end_datetime:
                        memberships.append(membership)
                    else:
                        memberships.append(membership)
            follower_item["memberships"] = memberships

        if not followers:
            return {
                "followers": [],
                "total_followers": total_followers,
            }

        followers_dict = {follower["player_id"]: follower for follower in followers}
        player_ids = list(followers_dict.keys())

        # Get mongodb_id, name and photo_url of players
        follower_info = await database.get_followers_user_info_db(player_ids)

        if not followers:
            return {
                "followers": [],
                "total_followers": total_followers,
            }

        # Add follower _id field to follower_info
        for i, follower in enumerate(follower_info):
            follower.update(followers_dict[follower["player_id"]])
            if "unfollowDate" in follower:
                del follower["unfollowDate"]
            follower_info[i] = follower

        return {
            "followers": follower_info,
            "total_followers": total_followers,
        }

    except Exception as e:
        utils.raise_exception(e=e)


async def create_follower_db(follower: schemas.CreateFollower):
    try:
        # Check if follower already exists
        existing_follower = mongodb_client[DBInfo.database][
            CollInfo.followers
        ].find_one({"club_id": follower.club_id, "player_id": follower.player_id})

    except Exception as e:
        utils.raise_exception(e=e)

    if existing_follower is not None:
        utils.raise_exception(
            message=f"Follower already exists for club_id: {follower.club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    try:
        # Following child club means automatically following parent club as well
        club_id = follower.club_id
        club_info = await internal.get_club_info_from_db(str(club_id))
        parent_club_info = club_info.get("parent_club_info")
        is_parent = (
            parent_club_info.get("has_child_club", True) if parent_club_info else False
        )

        parent_club_id = club_info.get("parentClubId")
        is_parent = (True if not parent_club_id or (isinstance(parent_club_id, str) and parent_club_id.strip() == "") else is_parent)

        # If it's a child club then we follow the parent club as well
        if not is_parent:

            # Check if follower already follows the praent club
            existing_follower = mongodb_client[DBInfo.database][
                CollInfo.followers
            ].find_one({"club_id": parent_club_id, "player_id": follower.player_id})
            if existing_follower is None:
                parent_follower = follower.copy()
                parent_follower.club_id = parent_club_id
                mongodb_client[DBInfo.database][CollInfo.followers].insert_one(
                    parent_follower.dict()
                )

        return mongodb_client[DBInfo.database][CollInfo.followers].insert_one(
            follower.dict()
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_club_subscribe_follower_ids(
    club_id: str, include_members: bool = False
):
    """
    Get all valid followers for club from the database.
    Args:
        club_id (str): Club ID
        include_members (bool): followers list include/exclude members
    Returns:
        List: A list of player ld
    """
    try:
        # Get followers of given club_id
        filters = {
            "club_id": club_id,
            "following": True,
            "$or": [{"subscribe": {"$exists": False}}, {"subscribe": True}],
        }

        if not include_members:
            filters["membership_id"] = None

        followers = list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                filters,
                {"player_id": 1},
            )
        )
        return [follower.get("player_id") for follower in followers]
    except Exception as e:
        utils.raise_exception(e=e)


async def get_valid_follower_ids(club_id: str, follower_list: List[str]):
    """
    Get all valid followers for club from the database.
    Args:
        club_id (str): Club ID
        follower_list (list): List of followers of club
    Returns:
        List: A list of player id
    """
    try:
        # Get the valid followers from the follower list
        existing_follower = list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {
                    "club_id": club_id,
                    "player_id": {"$in": follower_list},
                    "$or": [{"subscribe": {"$exists": False}}, {"subscribe": True}],
                },
                {"player_id": 1},
            )
        )
        return [follower.get("player_id") for follower in existing_follower]
    except Exception as e:
        utils.raise_exception(e=e)


async def unsubscribe_club_follower(club_id: str, player_id: str):
    """
    Update subscribe to false for a club
    Args:
        club_id : club id
        player_id: player id
    Returns:
        updated follower details
    """
    try:
        # Check if follower already exists
        existing_follower = mongodb_client[DBInfo.database][
            CollInfo.followers
        ].find_one({"club_id": club_id, "player_id": player_id})

    except Exception as e:
        utils.raise_exception(e=e)

    if not existing_follower:
        utils.raise_exception(
            message=f"Follower id: {player_id} doesn't exists for club_id: {club_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    try:
        updated_follower = mongodb_client[DBInfo.database][
            CollInfo.followers
        ].find_one_and_update(
            {"club_id": club_id, "player_id": player_id},
            {"$set": {"subscribe": False}},
            return_document=ReturnDocument.AFTER,
        )
        return updated_follower
    except Exception as e:
        utils.raise_exception(e=e)


async def send_email_to_the_followers(
    club_name: str,
    club_id: str,
    players_ids: List[str],
    subject: str,
    body: str,
    request_url: str,
):
    """
    Get all valid followers for club from the database.
    Args:
        club_name: name of the club
        club_id: unique identifier of clubs
        players_ids (list): List of players ids of club
        subject: subject of the email
        body: body of the email
        request_url: url of request
    Returns:
        List: A list of player id
    """
    try:
        player_infos = await get_players_email(players_ids)
        sg = SendGridAPIClient(config_loader.send_grid_config.get("api_key"))
        sender_email = config_loader.send_grid_config.get("no_reply_email")
        body = body + "%link%"
        for i in range(0, len(player_infos), 950):
            slided_player_list = player_infos[i : i + 950]
            message = Mail(
                subject=subject,
                html_content=await utils.get_email_body(body),
            )
            for player_info in slided_player_list:
                player_id = player_info.get("firebaseUID")
                token = await utils.generate_token(player_id + club_id)
                unsubscribe_url = f"{request_url}club/follower/unsubscribe?player_id={player_id}&club_id={club_id}&token={token}"
                replace_link = f'<br>Please <a href="{unsubscribe_url}">click here</a> to unsubscribe from club: {club_name}.<br><br>'
                personalization = Personalization()
                personalization.add_to(
                    To(player_info.get("email"), player_info.get("name"))
                )
                personalization.add_substitution(Substitution("%link%", replace_link))
                message.add_personalization(personalization)
            message.from_email = From(email=sender_email, name=club_name)
            sg.send(message)
        return True
    except Exception as e:
        logger.error("Send mail failed for sending email to club follower")
        utils.raise_exception(e=e)


async def get_unfollowed_followers_db(club_id: str, limit: int = 0, skip: int = 0):
    try:
        # Get followers of given club_id
        filters: Dict[str, Any] = {"club_id": club_id}
        filters["following"] = False

        total_followers = await database.get_filtered_follower_count(filters)
        followers = await database.get_filtered_followers(filters, limit, skip)

        if not followers:
            return {
                "followers": [],
                "total_followers": total_followers,
            }

        followers_dict = {follower["player_id"]: follower for follower in followers}
        player_ids = list(followers_dict.keys())

        # Get mongodb_id, name and photo_url of players
        follower_info = await database.get_followers_user_info_db(player_ids)

        if not followers:
            return {
                "followers": [],
                "total_followers": total_followers,
            }

        # Add follower _id field to follower_info
        for i, follower in enumerate(follower_info):
            follower.update(followers_dict[follower["player_id"]])
            follower_info[i] = follower

        return {
            "followers": follower_info,
            "total_followers": total_followers,
        }

    except Exception as e:
        utils.raise_exception(e=e)
