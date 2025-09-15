import time
from datetime import datetime, timedelta
from os import path
from typing import Any, List, Mapping, Sequence, Union

from bson.objectid import ObjectId
from dateutil.relativedelta import relativedelta
from fastapi import Request
from pymongo import ReturnDocument, UpdateOne

import database
import external_endpoint
import internal
import schemas
import utils
from CONSTANTS import ActionMessages, CollInfo, DBInfo
from database import mongodb_client


async def get_staff_name(user_id: str):
    """Get user name from user_id.

    Args:
        user_id (str) : ID of user.

    Returns:
        user_name (str) : Name of user.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.staffs].find_one(
            {"_id": user_id}, {"_id": 0, "name": 1}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def check_membership_exists(membership_id: str):
    """Check if membership exists.

    Args:
        membership_id (str) : ID of membership.

    Returns:
        membership (dict) : Membership.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
            {
                "_id": ObjectId(membership_id)
                if ObjectId.is_valid(membership_id)
                else membership_id,
                "removed": {"$ne": True},
            },
            {"_id": 1, "name": 1, "start_date": 1, "end_date": 1},
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def check_private_membership_fields_for_update(
    edit_membership: schemas.UpdateMembership,
):
    # Check membership type
    # membership_type = mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
    #     {"_id": ObjectId(membership_id)}, {"type": 1, "sub_type": 1}
    # )
    membership_type = edit_membership.dict()
    if (
        membership_type is not None
        and membership_type.get("type", "") == "Private"
        and (
            edit_membership.usp_1 is not None
            or edit_membership.usp_2 is not None
            or edit_membership.usp_3 is not None
            or edit_membership.usp_4 is not None
        )
    ):
        utils.raise_exception(
            message="Cannot update public membership fields price, period and usp, for private membership",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )
    if (
        membership_type is not None
        and membership_type.get("sub_type", "") == "BASIC"
        # and not (
        #     membership_type.get("type", "") == "Private"
        #     and membership_type.get("sub_type", "") == "ONE_TIME_PASS"
        # )
        and membership_type.get("price")
    ):
        del membership_type["price"]

    if "member_list" in membership_type:
        del membership_type["member_list"]
    return membership_type


async def members_count(membership_id: str):
    try:
        return mongodb_client[DBInfo.database][CollInfo.followers].count_documents(
            {"membership_id": membership_id}
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def is_membership_allowed(club_id: str) -> bool:
    club_infos = await internal.get_club_info_from_db(club_id)
    parent_club_info = club_infos.get("parent_club_info")
    is_parent = (
        parent_club_info.get("has_child_club", True) if parent_club_info else False
    )

    if not is_parent:
        parent_club_id = club_infos.get("parentClubId")
        if not parent_club_id or (isinstance(parent_club_id, str) and parent_club_id.strip() == ""):
            return True
        parent_infos = await internal.get_club_info_from_db(str(parent_club_id))
        parent_club_info = parent_infos.get("parent_club_info", {})
        allow_memberships = bool(
            parent_club_info.get("allow_membership", False)
            if parent_club_info
            else False
        )
        return bool(allow_memberships)

    return True


async def get_some_info_of_all_membershipsdb(club_ids: List[str]):
    """Get some information of All Club Memberships of the logged in club.
    Noted:
    This will include parent club id or child club ids if .

    Args:
        club_ids (List[str]) : List of club IDs.

    Returns:
        memberships (List[Dict[str, Union[int, str]]]) : List of memberships.
    """

    try:
        if len(club_ids) == 0:
            return []

        membership_query = {"club_id": {"$in": club_ids}, "removed": {"$ne": True}}

        memberships = list(
            mongodb_client[DBInfo.database][CollInfo.memberships].find(
                membership_query,
                {
                    "_id": {"$toString": "$_id"},
                    "name": 1,
                    "type": 1,
                    "sub_type": 1,
                    "price": 1,
                    "discount": 1,
                    "created_by": 1,
                    "hidden": 1,
                    "sports": 1,
                },
            )
        )

        if not memberships:
            return []

        membership_ids_with_created_by = {
            str(membership["_id"]): membership["created_by"]
            for membership in memberships
        }

        created_by_mapping_dict = {
            user.get("_id", user.get("player_id")): user["name"]
            for user in await database.get_users_id_names(
                list(membership_ids_with_created_by.values())
            )
        }

        followers_count_dict = {
            str(doc["_id"]): doc["count"]
            for doc in mongodb_client[DBInfo.database][
                CollInfo.player_membership
            ].aggregate(
                [
                    # Unwind the memberships array to deconstruct it into individual documents
                    {"$unwind": "$memberships"},
                    # Match the membership_ids within the memberships array
                    {
                        "$match": {
                            "memberships.membership_id": {
                                "$in": list(membership_ids_with_created_by.keys())
                            },
                        }
                    },
                    # Group by the membership_id and count the occurrences
                    {
                        "$group": {
                            "_id": "$memberships.membership_id",
                            "count": {"$sum": 1},
                        }
                    },
                ]
            )
        }

        for membership in memberships:
            membership["_id"] = str(membership["_id"])
            membership["total_members"] = followers_count_dict.get(membership["_id"], 0)
            membership["created_by"] = created_by_mapping_dict.get(
                membership["created_by"]
            )
        return memberships
    except Exception as e:
        utils.raise_exception(e=e)


async def get_club_membershipdb(membership_id: str):
    """Get the Club Membership for the given membership_id.

    Args:
        membership_id (str) : ID of membership.

    Returns:
        exception/ information
    """

    try:
        membership = mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
            {"_id": ObjectId(membership_id), "removed": {"$ne": True}}  # , {"_id": 0}
        )

        if membership is not None:
            membership["_id"] = str(membership["_id"])

            # Get the name of the user who created the membership from id
            # user_name = await get_staff_name(user_id=membership["managed_by"])
            # membership["managed_by"] = user_name["name"]

        return membership

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_club_membershipdb(membership_ids: List[str]):
    """Get information for all memberships from db.

    Args:
        membership_ids (List[str]): List of membership IDs.

    Returns:
        memberships (List[dict]): List of membership documents.
    """

    try:
        # Convert membership_ids to ObjectId type for querying
        object_ids = [ObjectId(m_id) for m_id in membership_ids]

        # Retrieve all memberships matching the given membership_ids
        memberships = list(
            mongodb_client[DBInfo.database][CollInfo.memberships].find(
                {"_id": {"$in": object_ids}}
            )
        )

        # Convert ObjectId to string in the _id field for each membership document
        for membership in memberships:
            membership["_id"] = str(membership["_id"])

        return memberships

    except Exception as e:
        utils.raise_exception(e=e)


async def add_new_club_membership(
    club_id: str,
    request_body: Union[
        schemas.InsertPrivateMembership, schemas.InsertPublicMembership
    ],
    request: Request,
    logged_in_user=None,
):
    """Adds new member to the memberships collection. Check validity of data.

    Args:
        new_member (schemas.Membership) : Information for new_member.

    Returns:
        schemas.POSTResponse
    """

    membership_info = request_body.dict()
    created_membership = None
    created_membership_info = None
    impacted_players = {}
    if request_body.type == "Private":
        private_memembership_info = schemas.InsertPrivateMembership(
            **membership_info, club_id=club_id
        )

        created_membership = await database.insert_membership_db(
            private_memembership_info.dict()
        )
        created_membership_info = private_memembership_info.dict()

        # Creates members from the list
        if membership_info.get("member_list", []):
            for member in membership_info["member_list"]:
                player_id = member.get("id")
                membership_id = str(created_membership.inserted_id)
                subscription_id = member.get("subscription_id")
                start_datetime = member.get("start_datetime")
                end_datetime = member.get("end_datetime")

                membership_data = schemas.Membership(
                    membership_id=membership_id,
                    subscription_id=subscription_id,
                    start_datetime=start_datetime,
                    end_datetime=end_datetime,
                )
                membership_data_dict = membership_data.dict()  # type: ignore
                # Now using the player_id as needed
                await internal.add_player_to_membershipdb(
                    schemas.InsertFollowerAndMember(
                        club_id=club_id,
                        player_id=player_id,
                        membership_type=request_body.type,
                        membership_id=str(created_membership.inserted_id),
                        start_datetime=membership_data_dict.get("start_datetime", None),
                        end_datetime=membership_data_dict.get("end_datetime", None),
                    ),
                    logged_in_user=logged_in_user,
                )
                impacted_players[player_id] = "PLAYER"

        # Sends invited from invite list
        if membership_info.get("invite_list", []):
            for email in membership_info.get("invite_list", []):
                invite = schemas.InviteIn(
                    club_id=club_id,
                    membership_id=str(created_membership.inserted_id),
                    player_email=email,
                )
                await internal.send_invite(invite_info=invite, request=request)

    elif request_body.type == "Public":
        public_membership_info = schemas.InsertPublicMembership(
            **membership_info, club_id=club_id
        )

        # Call Stripe API to create a product
        (
            stripe_product_id,
            stripe_price_id,
        ) = await external_endpoint.club_create_stripe_product_for_membership_with_auth(
            jwt=str(request.headers.get("Authorization")),
            club_info=await database.get_club_name_currency_db(club_id=club_id),
            membership_info=membership_info,
        )
        public_membership_info.product_id = stripe_product_id
        public_membership_info.price_id = stripe_price_id

        created_membership = await database.insert_membership_db(
            public_membership_info.dict()
        )
        created_membership_info = public_membership_info.dict()
    await internal.create_event_logs_for_membership(
        club_id,
        str(created_membership.inserted_id),
        logged_in_user,
        "MEMBERSHIP_CREATE",
        None,
        created_membership_info,
        created_membership_info["name"],
        created_membership_info["type"],
        impacted_players,
        "Membership created.",
    )

    try:
        user = await database.get_user_info_for_event_db(
            user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
        )
        # Create integration requests entry
        database.create_integration_requests_database(
            integration_data=schemas.CreateIntegrationRequest(
                action=ActionMessages.MEMBERSHIP_CREATE.value,
                status="pending",
                clubId=club_id,
                additionalInfo={
                    "membership": created_membership_info,
                    "user": user,
                    "member_list": membership_info.get("member_list", []),
                },
            )
        )
    except Exception as e:
        utils.raise_non_http_exception(e)

    return created_membership


async def update_club_membershipdb(
    membership_id: str, edit_membership: schemas.UpdateMembership, logged_in_user=None
):
    """Update Club Membership for the given membership_id

    Args:
        membership_id (str) : ID of membership.
        edit_membership (schemas.Membership) : Information for edit_membership.

    Returns:
        updated_membership (Dict[str, Union[int, str]]) : Updated membership.
    """

    membership = await check_private_membership_fields_for_update(
        edit_membership=edit_membership
    )

    try:
        prev_membership = mongodb_client[DBInfo.database][
            CollInfo.memberships
        ].find_one_and_update(
            {"_id": ObjectId(membership_id), "removed": {"$ne": True}},
            {"$set": membership},
            return_document=ReturnDocument.BEFORE,
        )
        new_doc = mongodb_client[DBInfo.database][CollInfo.memberships].find_one(
            {"_id": ObjectId(membership_id)}
        )

        updates = []
        # If edit_membership has member_list
        if edit_membership.member_list:
            # Create a list of players
            player_ids = [item.id for item in edit_membership.member_list]

            # Iterate over the member_list and append memberships to the existing memberships array
            for member in edit_membership.member_list:
                # First operation: update existing membership
                updates.append(
                    UpdateOne(
                        {
                            "club_id": new_doc["club_id"],  # type: ignore
                            "player_id": {"$in": player_ids},
                            "memberships.membership_id": membership_id,
                        },
                        {
                            "$set": {
                                "memberships.$.start_datetime": member.start_datetime,
                                "memberships.$.end_datetime": member.end_datetime,
                            }
                        },
                    )
                )

                # Second operation: add new membership if not exists
                updates.append(
                    UpdateOne(
                        {
                            "club_id": new_doc["club_id"],  # type: ignore
                            "player_id": {"$in": player_ids},
                            "memberships.membership_id": {"$ne": membership_id},
                        },
                        {
                            "$addToSet": {
                                "memberships": {
                                    "membership_id": membership_id,
                                    "start_datetime": member.start_datetime,
                                    "end_datetime": member.end_datetime,
                                }
                            }
                        },
                    )
                )
        # Execute all updates in one go
        if updates:
            mongodb_client[DBInfo.database][CollInfo.followers].bulk_write(updates)

        # Get members firebase ids
        membership_members = list(
            mongodb_client[DBInfo.database][CollInfo.followers].find(
                {"memberships.membership_id": membership_id},
                {"_id": 0, "player_id": 1},
            )
        )
        impacted_players = {item["player_id"]: "PLAYER" for item in membership_members}
        await internal.create_event_logs_for_membership(
            prev_membership.get("club_id"),
            membership_id,
            logged_in_user,
            "MEMBERSHIP_UPDATE",
            prev_membership,
            new_doc,
            new_doc.get("name"),  # type: ignore
            new_doc.get("type"),  # type: ignore
            impacted_players,
            "Mmbership Updated.",
        )
        try:
            user = await database.get_user_info_for_event_db(
                user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
            )
            membership_info = edit_membership.dict()
            # Create integration requests entry
            database.create_integration_requests_database(
                integration_data=schemas.CreateIntegrationRequest(
                    action=ActionMessages.MEMBERSHIP_UPDATE.value,
                    status="pending",
                    clubId=new_doc.get("club_id"),  # type: ignore
                    additionalInfo={
                        "membership": new_doc,
                        "user": user,
                        "member_list": membership_info.get("member_list", []),
                    },
                )
            )
        except Exception as e:
            utils.raise_non_http_exception(e)

        return new_doc

    except Exception as e:
        utils.raise_exception(e=e)


async def check_has_binding_period_passed(membership_info, subscription_info):
    current_datetime = datetime.now()
    # Calculate binding period in seconds if binding_period exists in membership_info
    binding_period_in_seconds = (
        int(membership_info["binding_period"]) * 30 * 24 * 60 * 60
        if membership_info.get("binding_period")
        else 0
    )
    # Calculate the expiration datetime by adding binding_period_in_seconds to subscription_info's createdAt datetime
    expiration_datetime = subscription_info["createdAt"] + timedelta(
        seconds=binding_period_in_seconds
    )

    return current_datetime >= expiration_datetime


async def calculate_end_date(
    start_date_ms, current_date_ms, membership_type, membership_info
):
    # Convert milliseconds to datetime objects
    start_date = datetime.utcfromtimestamp(start_date_ms / 1000.0)
    current_date = datetime.utcfromtimestamp(current_date_ms / 1000.0)

    def calculate_months_end_date(start_date, current_date):
        total_months = (current_date.year - start_date.year) * 12 + (
            current_date.month - start_date.month
        )
        if current_date.day >= start_date.day:
            total_months += 1
        return start_date + relativedelta(months=+total_months)

    if membership_type == "monthly":
        binding_period = membership_info.get("binding_period")
        # Calculate the total months between start date and current date
        if not binding_period or binding_period == "NO BINDING PERIOD":
            end_date = calculate_months_end_date(start_date, current_date)
        else:
            # Calculate the binding period end date
            binding_end_date = start_date + relativedelta(months=+int(binding_period))

            if current_date <= binding_end_date:
                # If current date is within the binding period, set end date to the binding end date
                end_date = binding_end_date
            else:
                end_date = calculate_months_end_date(start_date, current_date)

    elif membership_type == "yearly":
        # Calculate the total years between start date and current date
        total_years = current_date.year - start_date.year
        # If the current date month and day are greater than or equal to the start date month and day, increment the total years by 1
        if (current_date.month > start_date.month) or (
            current_date.month == start_date.month
            and current_date.day >= start_date.day
        ):
            total_years += 1
        # Calculate the end date by adding total_years to the start_date
        end_date = start_date + relativedelta(years=+total_years)
    else:
        raise ValueError("Invalid membership type. Use 'monthly' or 'yearly'.")

    # Convert the end date back to milliseconds
    end_date_ms = int(end_date.timestamp() * 1000)

    return end_date_ms - 86400000  # end date - 1 day


async def remove_club_membershipdb(
    membership_id: str, jwt_token: str, logged_in_user=None
):
    """Delete Club Membership for the given membership_id.

    Args:
        membership_id (str) : ID of membership.

    Returns:
        deleted_membership (pymongo.results.DeleteResult) : Result of deletion.
        deleted_members (pymongo.results.DeleteResult) : Result of deletion.
    """

    try:
        # Check if private or public membership. If private delete, else call NESTJS bulkClubMembershipCancellation. If it goes through delete the membership else abort session.
        membership_info = mongodb_client[DBInfo.database][
            CollInfo.memberships
        ].find_one(
            {"_id": ObjectId(membership_id)},
            {},
        )
        assert membership_info is not None, "Membership not found."

        modified_count = 0
        members = []
        if membership_info["type"] == "Public":
            response_dict = await external_endpoint.club_bulk_cancel_stripe_subscription_for_membership_with_auth(
                jwt_token,
                stripe_price_id=membership_info["price_id"],
                club_id=membership_info["club_id"],
            )

            if response_dict.get("success", False) is False:
                return None, 0
            # Update membership_id of all members to None
            members = list(
                mongodb_client[DBInfo.database][CollInfo.followers].find(
                    {
                        "memberships.membership_id": membership_id,
                        "memberships.end_datetime": None,
                    },
                    {"player_id": 1, "memberships": 1},
                )
            )

            subscription_ids = [
                membership.get("subscription_id", "")
                for member in members
                for membership in member.get("memberships", [])
                if membership["membership_id"] == membership_id
            ]

            subscription_infos = await database.get_subscription_info_created_at_dict(
                subscription_ids
            )
            operations = []
            for member in members:
                for membership in member.get("memberships", []):
                    if membership["membership_id"] == membership_id:
                        sub_created_at_ms = utils.UTC_to_ms(
                            subscription_infos.get(
                                membership.get("subscription_id"), None
                            )
                        )

                        if sub_created_at_ms:
                            # Calculate end_datetime based on the membership period
                            period = membership_info.get("period")
                            assert (
                                period is not None
                            ), "Period not found in membership info."
                            new_end_datetime = await calculate_end_date(
                                sub_created_at_ms,
                                int(time.time() * 1000),
                                period.lower(),
                                membership_info,
                            )

                        else:
                            new_end_datetime = int(time.time() * 1000)

                        modified_count += 1
                        # Construct the update operation
                        operations.append(
                            UpdateOne(
                                {
                                    "_id": member["_id"],
                                    "memberships.membership_id": membership_id,
                                },
                                {
                                    "$set": {
                                        "memberships.$[elem].end_datetime": new_end_datetime
                                    }
                                },
                                array_filters=[{"elem.membership_id": membership_id}],
                            )
                        )
            if operations:
                mongodb_client[DBInfo.database][CollInfo.followers].bulk_write(
                    operations
                )

        elif membership_info["type"] == "Private":

            members = list(
                mongodb_client[DBInfo.database][CollInfo.followers].find(
                    {
                        "memberships.membership_id": membership_id,
                    },
                    {"player_id": 1, "memberships": 1},
                )
            )
            # Update membership_id of all members to None
            deleted_members = mongodb_client[DBInfo.database][
                CollInfo.followers
            ].update_many(
                {"memberships.membership_id": membership_id},
                {
                    "$set": {
                        "membership_id": None,
                    },
                    "$pull": {"memberships": {"membership_id": membership_id}},
                },
            )
            modified_count = deleted_members.modified_count

        # Delete membership
        deleted_membership = mongodb_client[DBInfo.database][
            CollInfo.memberships
        ].find_one_and_update(
            {"_id": ObjectId(membership_id)}, {"$set": {"removed": True}}
        )
        if not deleted_membership:
            return None, 0

        # followers = await database.get_followers_from_membership_id_db(membership_id)
        prev_member_list = []
        for member in members:
            for mem_id in member.get("memberships", []):
                if mem_id["membership_id"] == membership_id:
                    prev_member_list.append(
                        {
                            "id": member.get("player_id"),
                            "subscription_id": mem_id.get("subscription_id", ""),
                            "start_datetime": mem_id["start_datetime"],
                            "end_datetime": mem_id["end_datetime"],
                        }
                    )
        followers_ids = [member.get("player_id") for member in members]

        # Get all player info of this membership
        player_infos = await database.get_players_info_for_notification(
            player_ids=followers_ids
        )

        if not player_infos:
            player_infos = []
        club_info = await database.get_club_name_photo_db(deleted_membership["club_id"])
        assert club_info, "Could not find club info."

        # Send notification to all players
        for player_info in player_infos:
            translate_canceled_membership = {
                "club_name": club_info["name"],
                "membership_name": deleted_membership["name"],
                "lang": player_info.get("lang"),
                "translation_type": "CANCELED_MEMBERSHIP",
            }
            translate_canceled_membership = schemas.TranslationDict(
                **translate_canceled_membership
            ).dict()
            # title with club name and date time with club_info timezone
            player_info["title"] = f"{club_info['name']}"
            player_info["body"] = utils.translator.translate(
                translate_canceled_membership
            )
            player_info["imageUrl"] = club_info["photo_url"]

            player_info["payload"] = {
                "id": membership_id,
                "type": "club",
                "section": "membership",
                "email": club_info["email"],
                "profileType": "club",
                "club_id": deleted_membership["club_id"],
            }

        if player_infos != []:
            await database.create_send_same_notifications_to_players(
                notifications_list=player_infos
            )

        impacted_players = {follower: "PLAYER" for follower in followers_ids}
        await internal.create_event_logs_for_membership(
            membership_info.get("club_id"),
            membership_id,
            logged_in_user,
            "MEMBERSHIP_DELETE",
            membership_info,
            None,
            membership_info.get("name"),
            membership_info.get("type"),
            impacted_players,
            "Membership Deleted.",
        )
        try:
            user = await database.get_user_info_for_event_db(
                user_id=logged_in_user[0], user_type=logged_in_user[1]["user_type"]
            )
            # Create integration request
            database.create_integration_requests_database(
                integration_data=schemas.CreateIntegrationRequest(
                    action=ActionMessages.MEMBERSHIP_DELETE.value,
                    status="pending",
                    clubId=membership_info.get("club_id"),
                    additionalInfo={
                        "membership": membership_info,
                        "user": user,
                        "member_list": prev_member_list,
                    },
                )
            )
        except Exception as e:
            utils.raise_non_http_exception(e=e)

        return deleted_membership, modified_count
    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_membersdb(membership_id: str):
    """Get some information of All Club Members for the given membership_id.

    Args:
        membership_id (str) : ID of membership.

    Returns:
        GetMembershipMembers
    """

    membership = await check_membership_exists(membership_id=membership_id)
    if membership is None:
        utils.raise_exception(
            message="Membership does not exist",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    try:
        # Get all members of the membership within their active period
        pipeline: Sequence[Mapping[str, Any]] = [
            {"$match": {"memberships.membership_id": membership_id}},
            {
                "$project": {
                    "filteredMembership": {
                        "$filter": {
                            "input": "$memberships",
                            "as": "membership",
                            "cond": {
                                "$eq": ["$$membership.membership_id", membership_id]
                            }
                        }
                    },
                    "player_id": 1,
                }
            },
            {"$unwind": "$filteredMembership"},
            {
                "$project": {
                    "_id": 1,
                    "player_id": 1,
                    "start_date": "$filteredMembership.start_datetime",
                    "end_date": "$filteredMembership.end_datetime",
                }
            },
        ]

        members_cursor = mongodb_client[DBInfo.database][CollInfo.player_membership].aggregate(
            pipeline
        )
        members = list(members_cursor)

        if not members:
            return []

        # Get name, photo_url, email, phone_number, address of each member
        for member in members:
            member["_id"] = str(member["_id"])
            player = await database.get_player_user_name_photo_or_doesnt_exists(
                member["player_id"]
            )
            member.update(player)

            member["membership_name"] = membership["name"]


        return members

    except Exception as e:
        utils.raise_exception(e=e)


async def send_invite(
    invite_info: schemas.InviteIn,
    request: Request,
):
    # sourcery skip: hoist-statement-from-if, merge-duplicate-blocks, remove-redundant-if
    # Check if membership exists

    membership = await database.get_membership_info(
        membership_id=invite_info.membership_id
    )
    if membership is None:
        return None, None

    # Get club info
    club = await database.get_club_id_name_photo_db(membership["club_id"])

    # create invite id
    invite_created = await internal.create_invite_id(invite=invite_info)
    if invite_created is None:
        return None

    invite_link = f"player/player_membership/be_a_member/?club_id={invite_info.club_id}"
    invite_link = path.join(str(request.url.netloc), invite_link)
    invite_link = invite_link.replace("\\", "/")
    invite_link = (
        f"http://{invite_link}"
        if "localhost" in invite_link or "0.0" in invite_link
        else f"https://{invite_link}"
    )

    # player = await database.check_player_user_email_exists(
    #     email=invite_info.player_email
    # )

    # # If player exists we send invite for logging in
    # if player:
    #     invite_path = f"player/player_membership/be_a_member/?invite_id={str(invite_created.inserted_id)}"
    #     invite_link = path.join(str(request.url.netloc), invite_path)
    #     invite_link = invite_link.replace("\\", "/")

    # # If player doesn't exist we send invite for signing up
    # else:
    #     invite_path = f"player/player_membership/be_a_member/?invite_id={str(invite_created.inserted_id)}"
    #     invite_link = path.join(str(request.url.netloc), invite_path)
    #     invite_link = invite_link.replace("\\", "/")

    # send invite link email to player_email address
    membership_info = {
        "name": membership["name"],
        "club_name": club["name"],
        "discount": membership["discount"],
        "information": membership["information"],
    }

    send_invite = await internal.send_invite_with_apikey(
        invite_link=invite_link,
        player_email=invite_info.player_email,
        membership=schemas.MembershipInvite(**membership_info),
    )

    return (None, None) if send_invite is None else (invite_created, send_invite)


async def hours_to_mins(time: str):
    h, m = time.split(":")
    return int(h) * 60 + int(m)


async def filter_player_memberships(follower_infos, start_datetime, end_datetime):
    """

    Check if the player membership is still active
    """

    filtered_results = []
    current_time_in_utc = int(time.time() * 1000)
    for result in follower_infos:
        player_id = result["player_id"]
        memberships = result.get("memberships", [])
        for membership in memberships:
            if (
                (
                    membership["start_datetime"] <= end_datetime
                    and (
                        membership.get("end_datetime") is None
                        or membership["end_datetime"] >= start_datetime
                    )
                )
                or (
                    membership["start_datetime"] <= start_datetime
                    and (
                        membership.get("end_datetime") is None
                        or membership["end_datetime"] >= end_datetime
                    )
                )
                or (
                    membership["start_datetime"] >= start_datetime
                    and (
                        membership.get("end_datetime") is None
                        or membership["end_datetime"] <= end_datetime
                    )
                )
            ):
                filtered_results.append(
                    {
                        "player_id": player_id,
                        "membership_id": membership["membership_id"],
                    }
                )
    return filtered_results


async def get_player_membership_discount_db(
    request_body: schemas.PlayerMembershipDiscount,
):
    # flake8: noqa: C901
    """Get discount given book time.

    Args:
        player_id: str
        club_id: str
        activity_type: str
        start_datetime: int
        end_datetime: int

    Returns:
        dict: {player_id: discount}
    """

    # check for parent club memberships
    parent_id = await internal.get_credit_hierachy_club_ids(request_body.club_id)
    follower_infos = []
    club_ids = (
        [request_body.club_id, parent_id]
        if parent_id is not None
        else [request_body.club_id]
    )
    for club_id in club_ids:
        follower_infos.extend(
            await database.get_players_membership_ids_db(
                club_id=club_id, player_ids=request_body.player_ids
            )
        )

    if not follower_infos:
        return {player_id: 0 for player_id in request_body.player_ids}

    # To check if the player membership is still active
    membership_ids = await filter_player_memberships(
        follower_infos, request_body.start_datetime, request_body.end_datetime
    )
    if not membership_ids:
        return {player_id: 0 for player_id in request_body.player_ids}

    # Try to get discount for multisport
    discounts = await database.get_player_membership_discount_infos_multisport_db(
        membership_ids=[
            membership_id.get("membership_id") for membership_id in membership_ids
        ],
        activity_type=request_body.activity_type,
        sport_type=request_body.sport_type,
        start_datetime=request_body.start_datetime,
        end_datetime=request_body.end_datetime,
    )

    try:
        if not discounts:
            return {player_id: 0 for player_id in request_body.player_ids}

        for membership_id in membership_ids:
            for discount in discounts:
                if membership_id["membership_id"] == discount["membership_id"]:
                    membership_id.update(discount)
                    break

        player_ids = [
            membership_id
            for membership_id in membership_ids
            if membership_id.get("discount_validity") is not None
            and membership_id.get("discount_validity")
            .get(request_body.activity_type)
            .get("status")
            and ObjectId.is_valid(
                membership_id.get("discount_validity")
                .get(request_body.activity_type)
                .get("slot_id")
            )
        ]

        if not player_ids:
            return {player_id: 0 for player_id in request_body.player_ids}

        # get the timezone of the club
        club_timezone = mongodb_client[DBInfo.database][CollInfo.clubs].find_one(
            {"_id": request_body.club_id}, {"timezone": 1}
        )

        if not club_timezone:
            utils.raise_exception(
                message=f"No TIMEZONE found for club_id: {request_body.club_id}"
            )

        if club_timezone:
            club_timezone = club_timezone.get("timezone")

            # print(f"\n Club Timezone: {club_timezone} \n")

        # convert UTC start timestamp to local timezone timestamp
        start_time = utils.convert_utc_ms_to_timezone_ms(
            request_body.start_datetime, club_timezone
        )

        ## Debugging:
        # print(f"Start time in local ms: {start_time}")

        # convert UTC end timestamp to local timezone timestamp
        end_time = utils.convert_utc_ms_to_timezone_ms(
            request_body.end_datetime, club_timezone
        )

        ## Debugging:
        # print(f"End time in local ms: {end_time}")

        start_day = await utils.ms_to_day_of_the_week(start_time)
        end_day = await utils.ms_to_day_of_the_week(end_time)

        start_time = utils.convert_utc_ms_to_timezone_datetime(
            request_body.start_datetime, club_timezone
        )
        end_time = utils.convert_utc_ms_to_timezone_datetime(
            request_body.end_datetime, club_timezone
        )

        ## For Debuggging:
        # print(f"\n Start Time: {start_time}")
        # print(f"\n End Time: {end_time}")

        start_time = str(start_time.replace(tzinfo=None))
        end_time = str(end_time.replace(tzinfo=None))

        added_mins = 0 if start_day == end_day else 1440
        start_time = await hours_to_mins(start_time.split(" ")[1][:5])
        end_time = (await hours_to_mins(end_time.split(" ")[1][:5])) + added_mins

        player_slots_ids = [
            ObjectId(
                discount_info["discount_validity"][request_body.activity_type][
                    "slot_id"
                ]
            )
            for discount_info in player_ids
        ]

        player_slots_map = {
            slot["_id"]: slot
            for slot in mongodb_client[DBInfo.database][CollInfo.slots].find(
                {"_id": {"$in": player_slots_ids}},
                {"_id": {"$toString": "$_id"}, "slot": 1},
            )
        }

        for discount_info in player_ids:
            slots = player_slots_map.get(
                discount_info["discount_validity"][request_body.activity_type].get(
                    "slot_id"
                )
            )

            if not slots:
                discount_info["discount"] = 0
                continue

            slot_times: List[int] = []
            for slot in slots["slot"]:
                if slot["weekday"] == start_day[:3]:
                    slot_start = await hours_to_mins(slot["start_time"])
                    slot_end = await hours_to_mins(slot["end_time"])
                    if slot_end == 0:
                        slot_end = 1440

                elif slot["weekday"] == end_day[:3] and added_mins == 1440:
                    slot_start = added_mins + await hours_to_mins(slot["start_time"])
                    slot_end = await hours_to_mins(slot["end_time"]) + added_mins
                    if slot_end == 1440:
                        slot_end += 1440
                else:
                    continue

                slot_times.extend((slot_start, slot_end))

            slot_times = sorted(slot_times)

            if not slot_times:
                discount_info["discount_percentage"] = 0
                continue

            # Discount calculation
            overlap_mins = await utils.get_overlap_mins(
                int(start_time), int(end_time), slot_times
            )
            base_discount = discount_info["discount"]
            book_time = (request_body.end_datetime - request_body.start_datetime) / (
                60 * 1000
            )
            discount = round((base_discount / book_time) * overlap_mins, 2)

            discount_info["discount_percentage"] = discount

        discounted_players = {}

        for discount_info in player_ids:
            player_id = discount_info.get("player_id")
            discount_percentage = discount_info.get("discount_percentage")

            if player_id is not None and discount_percentage is not None:
                if player_id not in discounted_players:
                    discounted_players[player_id] = discount_percentage
                else:
                    discounted_players[player_id] = max(
                        discounted_players[player_id], discount_percentage
                    )

        all_players = {player_id: 0 for player_id in request_body.player_ids}
        all_players.update(discounted_players)
        return all_players

    except Exception as e:
        utils.raise_exception(e=e)
