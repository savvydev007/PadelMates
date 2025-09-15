import time
from typing import Any, Dict, List, Optional

from bson.objectid import ObjectId
from dateutil.relativedelta import relativedelta
from pydantic import ValidationError
from pymongo import ReturnDocument

import database
import external_endpoint
import internal
import schemas
import utils
from CONSTANTS import DEFAULT_LEVEL_SYSTEM, ActionMessages, CollInfo, DBInfo
from database import mongodb_client
from log import logger


async def check_membership_exists(membership_id: str):
    """Check if membership exists in the database.

    Args:
        membership_id (str) : ID of membership.

    Returns:
        bool : True if membership exists.
    """

    try:
        return (
            mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
                {
                    "_id": (
                        ObjectId(membership_id)
                        if ObjectId.is_valid(membership_id)
                        else membership_id
                    )
                },
                {"_id": 1},
            )
            is not None
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_membership_name(membership_id: str):
    """Get membership name from membership ID.

    Args:
        membership_id (str) : ID of membership.

    Returns:
        str : Name of membership.
    """

    if await check_membership_exists(membership_id=membership_id) is False:
        utils.raise_exception(
            message=f"Membership not found for membership_id: {membership_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    try:
        return mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
            {"_id": ObjectId(membership_id)},
            {"_id": 0, "name": 1},
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def check_follower_and_member_exists(
    player_id: str, club_id: str, membership_id: str
):
    """Check if player exists in the database.

    Args:
        player_id (str) : ID of player.
        club_id (str) : ID of club.

    Returns:
        follower (dict) : Follower information.
    """

    try:
        follower = mongodb_client[DBInfo.database][CollInfo.player_membership].find_one(
            {"player_id": player_id, "club_id": club_id}
        )

    except Exception as e:
        utils.raise_exception(e=e)

    duplicate = False
    if follower is not None and follower.get("memberships") is not None:
        for item in follower.get("memberships"):
            if item["membership_id"] == membership_id:
                duplicate = True
    if duplicate:
        current_membership_name = await get_membership_name(membership_id=membership_id)
        utils.raise_exception(
            message=(
                f"Player is already a member of: "
                f"{current_membership_name.get('name')}"
            ),
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return follower


async def get_all_followers_and_members_db(club_ids: List[str]):
    """Get some information of All Club Members of the logged in club.

    Args:
        club_ids (List[str]) : List of club ID .

    Returns:
        schemas.GetFollowersAndMembers
    """

    try:
        members = list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {"club_id": {"$in": club_ids}},
                {
                    "_id": {"$toString": "$_id"},
                    "club_id": 1,
                    "player_id": 1,
                    "memberships": 1,
                    "credit": 1,
                    "following": 1,
                    "followDate": 1,
                },
            )
        )
        if not members:
            return []

        player_ids = []
        membership_ids = []
        for member in members:
            if member.get("player_id"):
                player_ids.append(member.get("player_id"))

            if member.get("memberships"):
                for item in member.get("memberships"):
                    if ObjectId.is_valid(item.get("membership_id")):
                        membership_ids.append(ObjectId(item.get("membership_id")))

        player_ids = list(set(player_ids))
        membership_ids = list(set(membership_ids))
        # Get the player_infos information from users collection
        player_infos = list(
            mongodb_client[DBInfo.database][CollInfo.users].find(
                {"firebaseUID": {"$in": player_ids}},
                {
                    "_id": 0,
                    "firebaseUID": 1,
                    "name": 1,
                    "photo_url": "$profilePic",
                },
            )
        )
        for member in members:
            for player_info in player_infos:
                if member.get("player_id") == player_info["firebaseUID"]:
                    player_info.pop("_id", None)
                    member.update(player_info)
                    break

        # Get the membership information from memberships collection
        membership_infos = list(
            mongodb_client[DBInfo.database][CollInfo.memberships].find(
                {"_id": {"$in": membership_ids}},
                {
                    "_id": {"$toString": "$_id"},
                    "name": 1,
                },
            )
        )
        membership_names_dict = {item["_id"]: item["name"] for item in membership_infos}
        for member in members:
            if member.get("memberships"):
                for item in member.get("memberships"):
                    if ObjectId.is_valid(item.get("membership_id")):
                        item["membership_name"] = membership_names_dict.get(
                            item.get("membership_id"), "Membership deleted."
                        )
        return members

    except Exception as e:
        utils.raise_exception(e=e)


async def get_a_member_infodb(club_id: str, player_id: str):
    """Get the member info from given member_id.

    Args:
        member_id (str) : ID of club_player_membership.

    Returns:
        exception/ information
    """

    try:
        player_membership = mongodb_client[DBInfo.database][
            CollInfo.player_membership
        ].find_one(
            {"player_id": player_id, "club_id": club_id},
            {
                "player_id": 1,
                "club_id": 1,
                "memberships": 1,
            },
        )
        if player_membership is None:
            player_membership = {}

        following_info = mongodb_client[DBInfo.database][CollInfo.followers].find_one(
            {"player_id": player_id, "club_id": club_id},
            {
                "player_id": 1,
                "club_id": 1,
                "following": 1,
                "followDate": 1,
            },
        )

        followDate = None

        if following_info is not None and following_info.get("following", False):
            followDate = following_info.get("followDate", None)

        player = await database.get_player_user_info_db(player_id=player_id)
        player_address = await database.get_player_address(player_id=player_id)
        player_preffered_playtime = (
            await database.get_player_user_preferred_play_times_with_mongodb_userid(
                player["mongodb_id"]
            )
        )
        # Get membership_id, subscription_id, followdate
        membership_infos = []
        subscription_infos = []
        memberships = player_membership.get("memberships", None)
        if memberships is not None:
            membership_ids = [ObjectId(item["membership_id"]) for item in memberships]
            subscription_ids = [
                ObjectId(item.get("subscription_id", None)) for item in memberships
            ]

            membership_infos = list(
                mongodb_client[DBInfo.database][CollInfo.memberships].find(
                    {"_id": {"$in": membership_ids}}
                )
            )
            for item in membership_infos:
                item["id"] = str(item["_id"])
                del item["_id"]

            subscription_infos = list(
                mongodb_client[DBInfo.database][CollInfo.subscriptions].find(
                    {"_id": {"$in": subscription_ids}},
                    {
                        "_id": 0,
                        "id": {"$toString": "$_id"},
                        "amount": 1,
                        "currency": 1,
                        "planDurationInMonth": 1,
                        "createdAt": 1,
                        "updatedAt": 1,
                    },
                )
            )

        if player is None:
            return None
        game_interest_info_list = list(
            mongodb_client[DBInfo.database][CollInfo.gameinterests].find(
                {"userId": str(player.get("mongodb_id", ""))}
            )
        )

        club_level_system = mongodb_client[DBInfo.database][CollInfo.clubs].find_one(
            {"_id": club_id}, {"levelSystem": 1, "_id": 0}
        )

        if club_level_system:
            # convert level according to sport type
            for item in game_interest_info_list:

                sport_type = item["gameType"].upper()
                matching_system = next(
                    (
                        item["system"]
                        for item in club_level_system.get("levelSystem", [])
                        if item["sportType"] == sport_type
                    ),
                    None,
                )

                if matching_system:
                    converted_level = await database.convert_player_level(
                        level=item["level"]["im"],
                        sport_type=sport_type,
                        current_system=DEFAULT_LEVEL_SYSTEM[sport_type],
                        target_system=matching_system,
                    )
                    item["level"]["im"] = converted_level
                    item["level"]["name"] = f"name{converted_level}"
                    item["level"]["des"] = f"des{converted_level}"

        member: Dict[str, Any] = {}
        member["address"] = player_address.get("address") if player_address else None
        member["name"] = player.get("name", "NAME NOT FOUND")
        member["photo_url"] = player.get("photo_url", "")
        member["email"] = player.get("email")
        member["phone_number"] = player.get("phone_number")
        member["user_mongo_id"] = str(player.get("mongodb_id", ""))
        # Converts to empty list if None
        member["preferred_playtime"] = (
            player_preffered_playtime.get("preferred_playtime", [])
            if player_preffered_playtime
            else []
        )
        member["followDate"] = followDate
        member["subscription_info"] = subscription_infos
        member["membership_info"] = membership_infos
        member["game_interests"] = game_interest_info_list
        member["memberships"] = memberships if memberships else []

        return member
    except Exception as e:
        utils.raise_exception(e=e)


async def get_parent_club_info_from_child_club_id(child_club_id):
    # Check if club is eligible to add a member

    pipeline = [
        {"$match": {"_id": child_club_id}},
        {
            "$lookup": {
                "from": CollInfo.clubs,
                "localField": "parentClubId",
                "foreignField": "_id",
                "as": "parent_club",
            }
        },
        {"$unwind": {"path": "$parent_club", "preserveNullAndEmptyArrays": True}},
        {"$project": {"_id": 0, "parent_club_info": "$parent_club.parent_club_info"}},
    ]
    db_result = list(
        mongodb_client[DBInfo.database][CollInfo.clubs].aggregate(pipeline)
    )
    result = db_result[0] if len(db_result) == 1 else {}  # type: ignore
    if result and result["parent_club_info"].get("has_child_club"):
        return result.get("parent_club_info")
    else:
        logger.info(f"Not a child club, {child_club_id}.")
        return {
            "has_child_club": False,
            "allow_membership": True,
            "allow_child_credits": True,
            "stand_alone": True,
        }


async def add_player_to_membershipdb(new_member, logged_in_user=None):  # noqa: C901
    """Create a new_member by adding a player to members collection with a given player_id and membership_id.

    Args:
        new_member (schemas.Member) : Member object.

    Returns:
        InsertOneResult
    """

    new_member = new_member.dict()  # type: ignore

    try:
        # Check if club is eligible to add a member
        parent_club_info = await get_parent_club_info_from_child_club_id(
            new_member["club_id"]
        )
        assert parent_club_info[
            "allow_membership"
        ], "This club does not have permission to add player."
    except Exception as e:
        utils.raise_exception(e=e)

    # If follower_id exists, then update the membership_id and credit
    # IF membership_id exists, then raise an exception
    follower_doc = mongodb_client[DBInfo.database][CollInfo.followers].find_one(
        {"player_id": new_member["player_id"], "club_id": new_member["club_id"]},
    )
    if follower_doc is None:
        mongodb_client[DBInfo.database][CollInfo.followers].insert_one(  # type: ignore
            schemas.CreateFollower(**new_member).dict()
        )
        follower_doc = mongodb_client[DBInfo.database][CollInfo.followers].find_one(
            {"player_id": new_member["player_id"], "club_id": new_member["club_id"]},
        )
    follower_info = await check_follower_and_member_exists(
        player_id=new_member["player_id"],
        club_id=new_member["club_id"],
        membership_id=new_member["membership_id"],
    )

    # Get membership_info
    membership_info = mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
        {"_id": ObjectId(new_member["membership_id"])},
        {"name": 1, "type": 1, "start_date": 1, "end_date": 1},
    )

    try:
        assert membership_info is not None, "The membership is invalid."
        if "start_datetime" in new_member and new_member["start_datetime"]:
            assert (
                membership_info["start_date"] <= new_member["start_datetime"]
            ), "Start time cannot be earlier than membership start time."
            if "end_datetime" in new_member and new_member["end_datetime"]:
                assert (
                    membership_info["end_date"] >= new_member["end_datetime"]
                ), "End time cannot be later than membership end time."
            else:
                new_member["end_datetime"] = membership_info["end_date"]
                if membership_info["type"] == "Public":
                    new_member[
                        "end_datetime"
                    ] = None  # Public memberships has end_datetime=None
        else:
            new_member["start_datetime"] = membership_info["start_date"]

        player_infos = await database.get_players_info_for_notification(
            player_ids=[new_member["player_id"]]
        )
        club_info = await database.get_club_name_photo_db(club_id=new_member["club_id"])
        player_info = player_infos[0] if player_infos else {}
        translate_add_membership_info = {
            "club_name": club_info.get("name"),
            "membership_name": membership_info.get("name"),
            "lang": player_info.get("lang"),
            "translation_type": "ADD_PLAYER_TO_THE_MEMBERSHIP",
        }
        translate_add_membership = schemas.TranslationDict(
            **translate_add_membership_info
        ).dict()
        notification_body = utils.translator.translate(translate_add_membership)
        if player_info and membership_info["type"] == "Private":
            notification_for_the_player = {
                "userId": player_info.get("userId"),
                "firebaseUID": player_info.get("firebaseUID"),
                "name": player_info.get("name"),
                "fcmToken": player_info.get("fcmToken"),
                "email": player_info.get("email"),
                "imageUrl": club_info["photo_url"],
                "title": membership_info["name"],
                "payload": {
                    "id": str(membership_info.get("_id")),
                    "type": "Membership",
                    "email": club_info.get("email"),
                    "profileType": "club",
                    "section": "membership",
                },
            }
            notification_for_the_player["body"] = notification_body
            await database.create_send_same_notifications_to_players(
                notifications_list=[notification_for_the_player]
            )

    except Exception as e:
        utils.raise_exception(e=e)

    class Object:
        inserted_id: str

    member = Object()
    # If follower_info is not None, then update the membership_id and credit
    if follower_info:
        try:
            updated_member_info = schemas.UpdateMember(
                membership_id=new_member[
                    "membership_id"
                ],  # shows the latest membership added
                credit=new_member["credit"],
                start_datetime=new_member["start_datetime"],
                end_datetime=new_member["end_datetime"],
            )
        except ValidationError as e:
            error_messages = e.errors()
            error_message = error_messages[0].get("msg")
            utils.raise_exception(e=e, message=error_message)
        if new_member["note"] is not None:
            updated_member_info.note = new_member["note"]
        # TODO change required
        updated_member = await update_members_membership_infodb(
            member_id=str(follower_doc.get("_id")),  # type: ignore
            member_info=updated_member_info,
            club_id=new_member["club_id"],
        )

        if updated_member is None:
            return None

        # Create a dummy object to return the inserted_id attribute
        member.inserted_id = str(follower_info.get("_id"))

    # if player_id and membership_id exists, then insert the new member
    elif await database.check_player_user_id_exists(
        new_member["player_id"]
    ) and await check_membership_exists(membership_id=new_member["membership_id"]):
        try:
            new_member["memberships"] = [
                {
                    "membership_id": new_member.get(
                        "membership_id"
                    ),  # shows the latest membership added
                    "subscription_id": None,
                    "start_datetime": new_member.get("start_datetime"),
                    "end_datetime": new_member.get("end_datetime"),
                }
            ]

            member = mongodb_client[DBInfo.database][CollInfo.player_membership].insert_one(  # type: ignore
                schemas.ClubPlayerMemberships(**new_member).dict()
            )
        except Exception as e:

            utils.raise_exception(e=e)

    # Event log
    new_follower_info = mongodb_client[DBInfo.database][
        CollInfo.player_membership
    ].find_one({"player_id": new_member["player_id"], "club_id": new_member["club_id"]})
    await internal.create_event_logs_for_membership(
        new_member["club_id"],
        new_member["membership_id"],
        logged_in_user,
        "MEMBER_ADD",
        follower_info,
        new_follower_info,
        membership_info["name"],  # type: ignore
        membership_info["type"],  # type: ignore
        {new_member["player_id"]: "PLAYER"},
        "Added new member to membership.",
    )

    # Create integration request
    try:
        user = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        database.create_integration_requests_database(
            integration_data=schemas.CreateIntegrationRequest(
                action=ActionMessages.MEMBERSHIP_PLAYER_ADD.value,
                status="pending",
                clubId=new_member["club_id"],
                additionalInfo={"member": new_follower_info, "user": user},
            )
        )
    except Exception as e:
        utils.raise_non_http_exception(e=e)
    return member


async def remove_member_from_a_membershipdb(
    member_id: str, membership_id: str, jwt_token: str, logged_in_user=None
):
    """Remove a member from a membership by setting end datetime for public memberships.

    Args:
        member_id (str): Follower ID.
        jwt_token (str): JWT token.

    Returns:
        Union[UpdateResult, None]
    """

    try:
        member = mongodb_client[DBInfo.database][CollInfo.player_membership].find_one(
            {"_id": ObjectId(member_id)}
        )
        assert member is not None, "Member not found."

        # Get membership
        membership_info = await database.get_membership_info(membership_id)
        assert membership_info is not None, "Membership not found."

        # Get player_mongodb_id
        player_mongodb_id = await database.get_player_mongo_id(
            player_id=member.get("player_id")
        )
        assert player_mongodb_id is not None, "Player not found."

        end_datetime = None

        if membership_info["type"] == "Public":

            sub_created_at = None
            # Get subscription createdAt
            for membership in member.get("memberships", []):
                if membership["membership_id"] == membership_id:
                    if membership["end_datetime"] is not None:
                        return {}  # Not removing a player who already cancelled
                    # assert (
                    #     membership["end_datetime"] is None
                    # ), f"{membership_info['name']} has been cancelled for this player."

                    subscription_id = membership.get("subscription_id", "")
                    subscription_info = await database.get_subscription_info(
                        subscription_id
                    )
                    assert (
                        subscription_info is not None
                    ), "No subscription info found. Could not remove membership."
                    sub_created_at = utils.UTC_to_ms(subscription_info.get("createdAt"))

            try:
                await external_endpoint.club_cancel_stripe_subscription_for_membership_with_auth(
                    jwt=jwt_token,
                    stripe_price_id=membership_info["price_id"],
                    player_mongo_id=player_mongodb_id["mongodb_id"],
                    club_id=membership_info["club_id"],
                )
            except Exception as e:
                logger.error(f"Failed to cancel stripe subscription for membership: {e}")

            # Calculate end_datetime based on the membership period
            period = membership_info.get("period")
            assert period is not None, "Period not found in membership info."
            end_datetime = await internal.calculate_end_date(
                sub_created_at, int(time.time() * 1000), period.lower(), membership_info
            )

            # Update memberships list to set end_datetime for public memberships
            update_member = mongodb_client[DBInfo.database][
                CollInfo.player_membership
            ].update_one(
                {
                    "_id": ObjectId(member_id),
                    "memberships.membership_id": membership_id,
                },
                {"$set": {"memberships.$.end_datetime": end_datetime}},
            )
        else:
            _ = mongodb_client[DBInfo.database][CollInfo.followers].update_one(
                {"_id": ObjectId(member_id)},
                {
                    "$set": {
                        "membership_id": None,
                        "payment_status": None,
                        "next_payment": None,
                    },
                },
            )
            update_member = mongodb_client[DBInfo.database][
                CollInfo.player_membership
            ].update_one(
                {"_id": ObjectId(member_id)},
                {
                    "$pull": {"memberships": {"membership_id": membership_id}},
                },
            )

        # Get all player info of this membership
        player_infos = await database.get_players_info_for_notification(
            player_ids=[member["player_id"]]
        )

        assert player_infos, "Could not find player infos."
        club_info = await database.get_club_name_photo_db(member["club_id"])
        assert club_info, "Could not find club info."

        # Send notification to all players
        for player_info in player_infos:
            # title with club name and date time with club_info timezone
            player_info["title"] = f"{club_info['name']}"
            player_info[
                "body"
            ] = f"Your membership [{membership_info['name']}] has been cancelled"
            player_info["imageUrl"] = club_info["photo_url"]

            player_info["payload"] = {
                "type": "club",
                "section": "membership",
                "email": club_info["email"],
                "profileType": "club",
                "club_id": membership_info["club_id"],
            }
        await database.create_send_same_notifications_to_players(
            notifications_list=player_infos
        )

        # Event log
        new_follower_info = mongodb_client[DBInfo.database][
            CollInfo.followers
        ].find_one({"player_id": member["player_id"], "club_id": member["club_id"]})
        membership_info = mongodb_client[DBInfo.database][
            CollInfo.memberships
        ].find_one({"_id": ObjectId(membership_id)}, {"_id": 0, "name": 1, "type": 1})
        await internal.create_event_logs_for_membership(
            member["club_id"],
            membership_id,
            logged_in_user,
            "MEMBER_REMOVE",
            member,
            new_follower_info,
            membership_info["name"],
            membership_info["type"],
            {member["player_id"]: "PLAYER"},
            "Removed a member from membership.",
        )

        try:
            # Create integration request
            user = await database.get_user_info_for_event_db(
                user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
            )
            database.create_integration_requests_database(
                integration_data=schemas.CreateIntegrationRequest(
                    action=ActionMessages.MEMBERSHIP_PLAYER_DELETE.value,
                    status="pending",
                    clubId=member["club_id"],
                    additionalInfo={"member": member, "user": user},
                )
            )
        except Exception as e:
            utils.raise_non_http_exception(e=e)

        return update_member if update_member.matched_count > 0 else None

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_memberships(club_id, player_id):
    return mongodb_client[DBInfo.database][CollInfo.player_membership].find_one(
        {"club_id": club_id, "player_id": player_id}
    )


async def update_members_membership_infodb(
    member_id: str,
    member_info: schemas.UpdateMember,
    club_id: str = "",
    update=False,
    logged_in_user=None,
):
    """Update the member information.

    Args:
        member_id (str) : ID of member.
        new_membership : New Membership ID.

    Returns:
        Union[UpdateResult, None]
    """

    try:
        # Get memberships from club_player_memberships
        follower_info = mongodb_client[DBInfo.database][CollInfo.followers].find_one(
            {"_id": ObjectId(member_id)}, {"player_id": 1}
        )
        assert follower_info is not None, "Follower not found."
        follower_membership_info = await get_player_memberships(
            club_id, follower_info["player_id"]
        )
        if update:
            # Get membership_info
            membership_info = mongodb_client[DBInfo.database][
                CollInfo.memberships
            ].find_one(
                {"_id": ObjectId(member_info.membership_id)},
                {"_id": 0, "name": 1, "type": 1, "start_date": 1, "end_date": 1},
            )

            assert (
                follower_membership_info is not None
                and follower_membership_info.get("memberships") is not None
            ), "No membership found for this follower."

            for item in follower_membership_info.get("memberships"):
                if item["membership_id"] == member_info.membership_id:
                    follower_member_info_dict = item
            member_info_dict = member_info.dict()
            # start and end datetime check
            assert membership_info is not None, "The membership is invalid."
            if (
                "start_datetime" in follower_member_info_dict
                and member_info_dict["start_datetime"]
            ):
                assert (
                    membership_info["start_date"] <= member_info_dict["start_datetime"]
                ), "Start time cannot be earlier than membership start time."
                follower_member_info_dict["start_datetime"] = member_info_dict[
                    "start_datetime"
                ]
                if (
                    "end_datetime" in follower_member_info_dict
                    and member_info_dict["end_datetime"]
                ):
                    assert (
                        membership_info["end_date"] >= member_info_dict["end_datetime"]
                    ), "End time cannot be later than membership end time."
                    follower_member_info_dict["end_datetime"] = member_info_dict[
                        "end_datetime"
                    ]
                else:
                    if "end_datetime" in membership_info:
                        follower_member_info_dict["end_datetime"] = membership_info[
                            "end_datetime"
                        ]
            else:
                if "start_datetime" in membership_info:
                    follower_member_info_dict["start_datetime"] = membership_info[
                        "start_datetime"
                    ]

        query: Dict[str, Any] = {}
        membership = None

        # if member_info.credit is not None:
        #     query["$inc"] = {"credit": member_info.credit}

        if member_info.membership_id is not None and await check_membership_exists(
            membership_id=member_info.membership_id
        ):
            if update:
                query["$set"] = {"memberships": follower_membership_info.get("memberships")}  # type: ignore
            else:
                query["$addToSet"] = {
                    "memberships": {
                        "membership_id": member_info.membership_id,
                        "subscription_id": None,
                        "start_datetime": member_info.start_datetime,
                        "end_datetime": member_info.end_datetime,
                    }
                }

        if query:
            membership = mongodb_client[DBInfo.database][
                CollInfo.player_membership
            ].find_one_and_update(
                {
                    "player_id": follower_membership_info["player_id"],
                    "club_id": follower_membership_info["club_id"],
                },
                query,
                return_document=ReturnDocument.AFTER,
            )

            if member_info.credit:
                club_credits_dict = schemas.ClubCredits(
                    club_id=club_id,
                    player_id=membership.get("player_id"),
                    type="CLUB_CREDITS",
                    purchased_credits=member_info.credit,
                    remaining_credits=member_info.credit,
                    note=member_info.note,
                )
                if member_info.credit_expire_date:
                    club_credits_dict.expire_at = utils.ms_to_UTC(
                        member_info.credit_expire_date
                    )
                else:
                    club_credits_dict.expire_at = (
                        utils.get_current_datetime_in_utc() + relativedelta(months=1)
                    )
                await database.create_club_credits_db(
                    club_credits_dict=club_credits_dict.dict()
                )

            try:
                user = await database.get_user_info_for_event_db(
                    user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
                )
                database.create_integration_requests_database(
                    integration_data=schemas.CreateIntegrationRequest(
                        action=ActionMessages.MEMBERSHIP_PLAYER_UPDATE.value,
                        status="pending",
                        clubId=club_id,
                        additionalInfo={"member": membership, "user": user},
                    )
                )
            except Exception as e:
                utils.raise_non_http_exception(e=e)

        return membership

    except Exception as e:
        utils.raise_exception(e=e)


async def get_player_id_from_member_id(member_id: str) -> Optional[str]:
    """Get the player id corresponding to the member_id

    Args:
        member_id (str) : id of club_followers.

    Returns:
        Optional[str]
    """

    collection = mongodb_client[DBInfo.database][CollInfo.followers]
    member = collection.find_one({"_id": ObjectId(member_id)}, {"player_id": 1})
    if member:
        return str(member.get("player_id"))
    return None
