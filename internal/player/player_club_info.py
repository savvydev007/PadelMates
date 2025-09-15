from typing import List, Optional

from bson import ObjectId
from pymongo import ReturnDocument

import database
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from internal import (
    get_all_club_membershipdb,
    get_available_credits_of_players,
    get_credit_hierachy_club_ids,
    get_follower_hierachy_club_ids,
)


async def get_status_info_of_a_follower_from_db(request_body=schemas.Follower):
    """Get status info of a follower from db

    Args:
        request_body (schemas.Follower): Follower model

    Returns:
        follower (dict): follower document
    """

    try:

        # Check if follower exists
        follower = mongodb_client[DBInfo.database][CollInfo.followers].find_one(
            {
                "club_id": request_body.club_id,
                "player_id": request_body.player_id,
            },
        )

        if not follower:
            # insert a follower document in db
            _ = mongodb_client[DBInfo.database][CollInfo.followers].insert_one(
                request_body.dict()
            )

            follower = mongodb_client[DBInfo.database][CollInfo.followers].find_one(
                {
                    "club_id": request_body.club_id,
                    "player_id": request_body.player_id,
                },
            )

        # Commenting this code for not raising error for when memebership is deleted but can still exists in follower doc.
        # memebership_status will be deprecated in the future
        # if follower:
        #     # Check if memberships array is not empty
        #     if "memberships" in follower and follower["memberships"] is not None:
        #         # Iterate through memberships to check if any membership_id is valid
        #         valid_memberships = [
        #             m
        #             for m in follower["memberships"]
        #             if ObjectId.is_valid(m.get("membership_id"))
        #         ]
        #         if valid_memberships:
        #             # Note: We are just choosing the first one here. In the future, this might need to be changed if
        #             # we want to do different thing

        #             # membership_id = valid_memberships[0]["membership_id"]
        #             # membership = await get_club_membershipdb(
        #             #     membership_id=membership_id
        #             # )
        #             # assert (
        #             #     membership
        #             # ), f"Membership not found for membership_id: {membership_id}"

        #             # membership = schemas.GetMembershipInfo(**membership).dict()
        #             # follower["discount"] = membership["discount"]
        #             follower["membership_status"] = True
        #         else:
        #             follower["membership_status"] = False
        #     else:
        #         follower["membership_status"] = False

        follower["multi_membership"] = True  # type: ignore
        return follower

    except Exception as e:
        utils.raise_exception(e=e)


async def get_status_info_of_all_followers_from_db(
    request_body: List[schemas.Follower],
):
    """Get status info of all followers from db.

    Args:
        request_body (List[Follower]): List of Follower models.

    Returns:
        followers (List[dict]): List of follower documents.
    """

    try:
        # Get all club_id and player_id pairs from the list of Follower models
        follower_identifiers = [
            {"club_id": follower.club_id, "player_id": follower.player_id}
            for follower in request_body
        ]

        # Retrieve all followers matching the club_id and player_id pairs
        followers = list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {"$or": follower_identifiers}
            )
        )

        # Extract existing club_id, player_id pairs from retrieved followers
        existing_pairs = {
            (follower["club_id"], follower["player_id"]) for follower in followers
        }

        # Convert the Follower model to a dictionary and append to the list
        # if the club_id, player_id pair is not in the existing pairs
        followers_to_insert = [
            follower.dict()
            for follower in request_body
            if (follower.club_id, follower.player_id) not in existing_pairs
        ]

        # Insert the missing follower documents into the database
        if followers_to_insert:
            inserted_ids = (
                mongodb_client[DBInfo.database][CollInfo.followers]
                .insert_many(followers_to_insert)
                .inserted_ids
            )

            # Update the follower documents with their inserted IDs
            for i, follower_id in enumerate(inserted_ids):
                followers_to_insert[i]["_id"] = follower_id

            # Append the inserted follower documents to the list of followers
            followers.extend(followers_to_insert)

        # Prepare a set to store unique membership_ids
        membership_ids_set = set()

        for follower in followers:
            follower["membership_status"] = ObjectId.is_valid(
                follower.get("membership_id")
            )

            if follower["membership_status"]:
                membership_ids_set.add(follower["membership_id"])

        # Convert the set of membership_ids to a list for fetching memberships
        membership_ids = list(membership_ids_set)

        # Fetch all memberships using a single query
        memberships = await get_all_club_membershipdb(membership_ids)

        # Create a dictionary of memberships for efficient lookup
        membership_dict = {membership["_id"]: membership for membership in memberships}

        # Update followers with relevant membership information
        for follower in followers:
            if follower["membership_status"]:
                membership = membership_dict.get(follower["membership_id"])
                follower["discount"] = membership["discount"] if membership else None

        return followers

    except Exception as e:
        utils.raise_exception(e=e)


async def update_status_info_of_a_follower_in_db(
    club_id: str, player_id: str, request_body: schemas.UpdatePlayerClubStatus
):
    """Update status info of a follower in db

    Args:
        club_id (str): club id
        player_id (str): player id
        request_body (schemas.UpdatePlayerClubStatus): UpdatePlayerClubStatus model

    Returns:
        follower (dict): follower document
    """

    # Make notification status False, if player unfollows the club
    if request_body.following is not None and request_body.following is False:
        request_body.notification = schemas.Notification(status=False)

    try:
        return mongodb_client[DBInfo.database][CollInfo.followers].find_one_and_update(
            {"club_id": club_id, "player_id": player_id},
            {"$set": request_body.dict(exclude_none=True)},
            return_document=ReturnDocument.AFTER,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def get_next_reward_coins(club_id: str, club_coin: int) -> Optional[int]:
    """Get next reward coins

    Args:
        club_id (str): club id
        club_coin (int): club coin

    Returns:
        Optional[int]: next reward coins
    """

    try:
        # Query to get next reward coins
        # Sort the rewards in ascending order of coins
        # Get the first reward with coins greater than club coins
        reward = list(
            mongodb_client[DBInfo.database][CollInfo.rewards]
            .find(
                {
                    "club_id": club_id,
                    "status": True,
                    "coin": {"$gt": club_coin},
                    "removed": {"$ne": True},
                },
                {"coin": 1},
            )
            .sort("coin", 1)
            .limit(1)
        )

    except Exception as e:
        utils.raise_exception(e=e)

    return reward[0]["coin"] if reward else None


async def get_clubs_followed_by_player_from_db(
    player_id: str, latitude: float, longitude: float
):
    try:
        # Get clubs followed by player
        club_player_infos = list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {"player_id": player_id, "following": True}, {"_id": 0}
            )
        )

        if club_player_infos:
            # Get club ids
            club_ids = [
                club_player_info["club_id"] for club_player_info in club_player_infos
            ]

            # Get club info for each club
            club_infos = list(
                mongodb_client[DBInfo.database][CollInfo.clubs].find(
                    {
                        # "loc": {
                        #     "$nearSphere": {
                        #         "$geometry": {
                        #             "type": "Point",
                        #             "coordinates": [longitude, latitude],
                        #         }
                        #     }
                        # },
                        "_id": {"$in": club_ids},
                        "parent_club_info.stand_alone": {"$ne": False},
                        "removed": {"$ne": True},
                    },
                    {
                        "opening_hours": 0,
                    },
                )
            )

            # Add distance_in_km to club_info
            for club_info in club_infos:
                for club_player_info in club_player_infos:
                    if club_player_info["club_id"] == club_info["_id"]:
                        club_latitude = club_info.get("loc", 0)
                        club_latitude = (
                            club_latitude
                            if club_latitude == 0
                            else club_latitude["coordinates"][1]
                        )
                        club_longitude = club_info.get("loc", 0)
                        club_longitude = (
                            club_longitude
                            if club_longitude == 0
                            else club_longitude["coordinates"][0]
                        )

                        club_info[
                            "distance_in_km"
                        ] = await utils.distance_between_two_coordinates(
                            player_latitude=latitude,
                            player_longitude=longitude,
                            club_latitude=club_latitude,
                            club_longitude=club_longitude,
                        )
                        club_info.update(club_player_info)
                        break

        else:
            club_infos = []

        # mongodb_id to query favoritecenters and locations collection for non-registered clubs
        mongodb_id = await database.get_player_user_mongodb_id(player_id=player_id)

        assert isinstance(
            mongodb_id, dict
        ), f"MongoDB id not found for player {player_id}"
        mongodb_id = mongodb_id.get("_id")
        assert isinstance(
            mongodb_id, str
        ), f"MongoDB id not found for player {player_id}"

        # Get favorite centers of player
        favorite_centers = list(
            mongodb_client[DBInfo.database][CollInfo.favoritecenters].find(
                {"userId": mongodb_id}, {"_id": 0}
            )
        )

        # print(f"\n favorite_centers: {favorite_centers}\n")

        if favorite_centers:
            # Get center_ids
            center_ids = [
                ObjectId(favorite_center["centerId"])
                for favorite_center in favorite_centers
            ]

            # Get center info for each center
            center_infos = list(
                mongodb_client[DBInfo.database][CollInfo.locations].find(
                    {
                        # "loc": {
                        #     "$nearSphere": {
                        #         "$geometry": {
                        #             "type": "Point",
                        #             "coordinates": [longitude, latitude],
                        #         }
                        #     }
                        # },
                        "_id": {"$in": center_ids},
                    },
                    {
                        "openingHours": 0,
                    },
                )
            )

            # print(f"\n center_infos: {center_infos}\n")

            # Add distance_in_km to center_info
            for center_info in center_infos:
                center_info["mongodb_id"] = str(center_info["_id"])
                center_info["_id"] = None
                center_info["following"] = True
                center_info[
                    "distance_in_km"
                ] = await utils.distance_between_two_coordinates(
                    player_latitude=latitude,
                    player_longitude=longitude,
                    club_latitude=center_info["loc"]["coordinates"][1],
                    club_longitude=center_info["loc"]["coordinates"][0],
                )

                ## To add any fields from fav center to center_info
                # for favorite_center in favorite_centers:
                #     if favorite_center["centerId"] == center_info["mongodb_id"]:
                #         center_info.update(favorite_center)
                #         break

        else:
            center_infos = []

        # Remove duplicates from center_infos that are also in club_infos
        if center_infos:
            for club_info in club_infos:
                for center_info in center_infos[:]:
                    if club_info.get("location_id") == center_info["mongodb_id"]:
                        center_infos.remove(center_info)
                        break

        if not club_infos and not center_infos:
            return []

        # Combine club_infos and center_infos
        combined_infos = club_infos + center_infos
        # Sort combined_infos by distance_in_km
        return sorted(combined_infos, key=lambda x: x["distance_in_km"])  # type: ignore

    except Exception as e:
        utils.raise_exception(e=e)


# async def get_clubs_followed_by_player_from_db(
#     player_id: str, latitude: float, longitude: float
# ):

#     try:
#         # Get clubs followed by player with players coins in each club
#         clubs_and_coins = list(
#             mongodb_client[DBInfo.database][CollInfo.followers].find(
#                 {"player_id": player_id}, {"_id": 0}
#             )
#         )

#         if not clubs_and_coins:
#             return []

#         # Get club ids
#         club_ids = [club_and_coin["club_id"] for club_and_coin in clubs_and_coins]

#         clubs = list(
#             mongodb_client[DBInfo.database][CollInfo.clubs].find(
#                 {
#                     "loc": {
#                         "$nearSphere": {
#                             "$geometry": {
#                                 "type": "Point",
#                                 "coordinates": [longitude, latitude],
#                             }
#                         }
#                     },
#                     "_id": {"$in": club_ids},
#                 }
#             )
#         )

#         # Get club info for each club
#         for club in clubs:
#             for club_and_coin in clubs_and_coins:

#                 if club_and_coin["club_id"] == club["_id"]:

#                     club[
#                         "distance_in_km"
#                     ] = await utils.distance_between_two_coordinates(
#                         player_latitude=latitude,
#                         player_longitude=longitude,
#                         club_latitude=club["loc"]["coordinates"][1],
#                         club_longitude=club["loc"]["coordinates"][0],
#                     )
#                     club.update(club_and_coin)
#                     break

#         return clubs
#     except Exception as e:
#         utils.raise_exception(e=e)


async def get_following_club_coins_info(player_id: str):
    """Get following club coins info

    Args:
        player_id (str): player id

    Returns:
        following_club_coins_info (List[dict]): List of club coins info
    """

    club_follower_docs = await database.get_clubs_followed_by_player_db(player_id)
    if not club_follower_docs:
        return []

    try:
        club_ids = [
            club_follower_doc["club_id"] for club_follower_doc in club_follower_docs
        ]
        if not club_ids:
            return []

    except Exception as e:
        utils.raise_exception(e=e)

    club_docs = await database.get_clubs_address_db(club_ids)  # get address and city
    if not club_docs:
        return []

    try:
        club_id_to_address_and_city = {
            club_doc["_id"]: {
                "club_name": club_doc["name"],
                "address": club_doc["address"],
                "city": club_doc["city"],
            }
            for club_doc in club_docs
        }

        # remove club_follower_doc if club_id not in club_id_to_address_and_city
        club_follower_docs = [
            club_follower_doc
            for club_follower_doc in club_follower_docs
            if club_follower_doc["club_id"] in club_id_to_address_and_city
        ]

        if not club_follower_docs:
            return []

        for club_follower_doc in club_follower_docs:
            club_follower_doc.update(
                club_id_to_address_and_city[club_follower_doc["club_id"]]
            )

        club_reward_coin_dicts = [
            {
                "club_id": club_follower_doc["club_id"],
                "club_coin": club_follower_doc["club_coin"],
            }
            for club_follower_doc in club_follower_docs
        ]

    except Exception as e:
        utils.raise_exception(e=e)

    active_reward_docs = await database.get_clubs_with_rewards_db(club_ids)
    if not active_reward_docs:
        return club_follower_docs

    reward_docs = await database.get_clubs_next_reward_coins_db(club_reward_coin_dicts)

    try:
        club_id_to_active_reward = {
            reward_doc["club_id"]: reward_doc["active_reward_system"]
            for reward_doc in active_reward_docs
        }

        if reward_docs:
            club_id_to_reward_coin = {
                reward_doc["_id"]: reward_doc["coin"] for reward_doc in reward_docs
            }

        for i, club_follower_doc in enumerate(club_follower_docs):
            club_follower_docs[i][
                "active_reward_system"
            ] = club_id_to_active_reward.get(club_follower_doc["club_id"], False)

            if reward_docs:
                club_follower_docs[i]["next_reward_coin"] = (
                    0
                    if club_id_to_reward_coin.get(club_follower_doc["club_id"], 0) == 0
                    else club_id_to_reward_coin[club_follower_doc["club_id"]]
                    - club_follower_doc["club_coin"]
                )

    except Exception as e:
        utils.raise_exception(e=e)

    return club_follower_docs


async def get_searched_players(
    activity_record_id: Optional[str],
    club_id: str,
    follower: Optional[bool],
    either: bool,
    member: Optional[bool],
    player_name: Optional[str],
    limit: int,
    skip: int,
):
    """Get searched players
        - from activity_record_id, get players list to exclude from the search
        - get all players whose name matches with player_name
        - if follower is True, get all players who are following the club_id
        - if member is True, get all players who are members of the club_id
        - if both follower and member are True, get all players who are following and members of the club_id
        - if both follower and member are False, get all players who are not following and not members of the club_id

    Args:
        activity_record_id (str): activity record id
        club_id (str): club id
        follower (bool): follower
        member (bool): member
        player_name (str): player name
        limit (int): limit
        skip (int): skip

    Returns:
        searched_players (List[dict]): List of searched players
    """

    activity_record_doc = None
    exclude_player_ids = []

    if activity_record_id:
        activity_record_doc = await database.get_activity_record_players_db(
            activity_record_id=activity_record_id
        )

    try:
        if activity_record_doc:
            for player in activity_record_doc["players"]:
                if isinstance(player, str):
                    exclude_player_ids.append(player)

                elif isinstance(player, list):
                    exclude_player_ids.extend(player)

    except Exception as e:
        utils.raise_exception(e=e)

    # Get child clubs
    child_club_ids = await get_follower_hierachy_club_ids(club_id)
    print(child_club_ids)
    # Get all followers / members of the club
    club_follower_docs = await database.get_club_follower_member_db(
        club_ids=child_club_ids,
        follower=follower,
        either=either,
        member=member,
        exclude_player_ids=exclude_player_ids,
    )

    if not club_follower_docs:
        return []

    player_id_to_follower_doc_dict = {}

    try:
        player_id_to_follower_doc_dict = {
            club_follower_doc["player_id"]: club_follower_doc
            for club_follower_doc in club_follower_docs
        }
        player_ids = list(player_id_to_follower_doc_dict.keys())

    except Exception as e:
        utils.raise_exception(e=e)

    # Parent check
    parent_id = await get_credit_hierachy_club_ids(club_id=club_id)
    player_credit_info = await database.get_available_credit_info_of_players(
        club_id=club_id, player_ids=player_ids, parent_id=parent_id
    )

    # Get all players whose name matches with player_name
    player_docs = await database.search_players_by_name_db(
        player_name=player_name, player_ids=player_ids, limit=limit, skip=skip
    )
    if not player_docs:
        return []

    try:
        for player_doc in player_docs:
            follower_doc = player_id_to_follower_doc_dict.get(player_doc["firebase_id"])
            if follower_doc:
                player_doc.update(follower_doc)
            player_doc["credit_info"] = player_credit_info.get(
                player_doc["firebase_id"], []
            )
            player_doc["credit"] = await get_available_credits_of_players(
                player_doc["credit_info"]
            )

    except Exception as e:
        utils.raise_exception(e=e)

    return player_docs
