import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Set

from bson import ObjectId
from dateutil.relativedelta import relativedelta
from fastapi import Request
from pymongo import ReturnDocument

import database
import external_endpoint
import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client


async def subscripte_to_membership(
    request_body: schemas.AddPlayerToMembership,
):
    """Create a member by adding a player to a membership.

    Args:
        request_body (schemas.AddPlayerToMembership) : Information for request_body.

    Returns:
        Pymongo InsertOneResult
    """
    subscription_info = await database.get_subscription_info(
        str(request_body.subscription_id)
    )
    if (
        subscription_info is None
        or subscription_info.get("status") != "SUBSCRIPTION_SUCCESS"
    ):
        utils.raise_exception(
            message=f"Subscription info not found in database for: {request_body.subscription_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    # Check if membership info exists in the database
    membership_info = await get_membershipinfo_from_db(request_body.player_id)
    if membership_info is None:
        # If membership info does not exist, then create a new membership info
        player_membership_info = schemas.PlayerMembershipInfo(
            player_id=request_body.player_id,
            birth_date=request_body.birth_date,
            phone_number=request_body.phone_number,
            address=request_body.address,
            postal_no=request_body.postal_no,
            county=request_body.county,
            country=request_body.country,
        )
        _ = await add_membershipinfo_in_db(player_membership_info)

    else:
        # If membership info exists, then update the membership info
        update_player_membership_info = schemas.UpdatePlayerMembershipInfo(
            birth_date=request_body.birth_date,
            phone_number=request_body.phone_number,
            address=request_body.address,
            postal_no=request_body.postal_no,
            county=request_body.county,
            country=request_body.country,
        )
        _ = await update_membershipinfo_in_db(
            membershipinfo_id=str(membership_info["_id"]),
            request_body=update_player_membership_info,
        )

    next_payment = datetime.now(timezone.utc) + relativedelta(
        months=subscription_info.get("planDurationInMonth")
    )
    request_body.next_payment = int(next_payment.timestamp() * 1000)

    # Add a new member
    member = await database.insert_new_member_db(
        follower_info=schemas.InsertFollowerDoc(**request_body.dict(exclude=None))
    )
    # Check if member is created
    if member is None:
        utils.raise_exception(
            message=(
                f"You are already a member of this membership. So "
                f"Member not created for player_id: {request_body.player_id} "
                f"and membership_id: {request_body.membership_id}"
            ),
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return member


async def get_all_membershipsdb(club_id: str, player_id: str):
    """Get information of All Club Memberships of the logged in club.

    Args:
        club_id (str) : ID of club.

    Returns:
        memberships (List[Dict[str, Union[int, str]]]) : List of memberships.
    """

    try:
        current_time = int(time.time() * 1000)  # current time in milliseconds
        cursor = mongodb_client[DBInfo.database][CollInfo.memberships].find(
            {
                "club_id": club_id,
                "$or": [{"type": "Public"}, {"sub_type": "ONE_TIME_PASS"}],
                # "hidden": {"$ne": True},
                # "start_date": {"$lte": current_time},
                "$and": [
                    {"$or": [{"end_date": {"$gte": current_time}}, {"end_date": None}]}
                ],
                "price": {"$gte": 0},
            }
        )

        memberships = list(cursor)

        if not memberships:
            return []

        # Get player current membership ids
        player_membership_info = await database.get_player_membership_id_db(
            club_id=club_id, player_id=player_id
        )

        player_membership_ids: Set[Any] = set()
        if player_membership_info is not None:
            player_membership_ids = {
                membership["membership_id"]
                for membership in player_membership_info.get("memberships", [])
                # if membership["start_datetime"] <= current_time # No need to check the times
                if (
                    membership["end_datetime"] is None
                    or current_time <= membership["end_datetime"]
                )
            }  # type: ignore

        for membership in memberships:
            membership["_id"] = str(membership["_id"])
            # Comment out the line below if member_count is required
            # membership["total_members"] = await internal.members_count(membership["_id"])

            membership["is_member"] = membership["_id"] in player_membership_ids

        return memberships

    except Exception as e:
        utils.raise_exception(e=e)


async def get_all_memberships_of_a_player_from_db(player_id: str):
    """Get information of All Memberships of the logged in player.

    Args:
        player_id (str) : ID of player.

    Returns:
        memberships (List[Dict[str, Any]]) : List of memberships.
    """

    try:
        # Get player current membership ids
        follower_docs = list(
            mongodb_client[DBInfo.database][CollInfo.player_membership].find(
                {"player_id": player_id}
            )
        )

        # Return empty list if no memberships found
        if not follower_docs:
            return []

        # Collect all unique membership IDs from the follower documents

        membership_ids = set()
        for doc in follower_docs:
            for membership in doc.get("memberships", []):
                membership_ids.add(ObjectId(membership["membership_id"]))

        # Retrieve membership information from the memberships collection
        memberships_info = list(
            mongodb_client[DBInfo.database][CollInfo.memberships].find(
                {"_id": {"$in": list(membership_ids)}}
            )
        )
        membership_info_map = {str(info["_id"]): info for info in memberships_info}
        # Create a mapping of membership IDs to their respective information

        # Collect all club IDs from the membership information
        membership_club_ids = [membership["club_id"] for membership in memberships_info]
        memberships_club_info_docs = list(
            mongodb_client[DBInfo.database][CollInfo.clubs].find(
                {"_id": {"$in": membership_club_ids}},
                {
                    "name": 1,
                    "timezone": 1,
                    "currency": 1,
                    "address": 1,
                    "postal_code": 1,
                    "city": 1,
                    "state": 1,
                    "country": 1,
                },
            )
        )
        memberships_club_info_docs_map = {
            doc["_id"]: doc for doc in memberships_club_info_docs
        }

        # Construct the final memberships list
        memberships_return = []
        for doc in follower_docs:
            for membership in doc.get("memberships", []):
                membership_id = membership["membership_id"]
                mem_info = membership_info_map.get(membership_id)

                if mem_info:
                    club_info = memberships_club_info_docs_map.get(mem_info["club_id"])
                    if club_info:
                        memberships_return.append(
                            {
                                "_id": membership_id,
                                "name": mem_info.get("name", []),
                                "type": mem_info.get("type", []),
                                "sub_type": mem_info.get(
                                    "sub_type",
                                ),
                                "club_id": mem_info.get("club_id", []),
                                "created_by": mem_info.get("created_by", []),
                                "managed_by": mem_info.get("managed_by", []),
                                "product_id": mem_info.get("product_id"),
                                "price_id": mem_info.get("price_id"),
                                "player_start_datetime": membership.get(
                                    "start_datetime"
                                ),
                                "player_end_datetime": membership.get("end_datetime"),
                                "start_date": mem_info.get("start_date"),
                                "end_date": mem_info.get("end_date"),
                                "price": mem_info.get("price"),
                                "period": mem_info.get("period"),
                                "binding_period": mem_info.get("binding_period"),
                                "duration": mem_info.get(
                                    "duration",
                                ),
                                "usp_1": mem_info.get("usp_1"),
                                "usp_2": mem_info.get("usp_2"),
                                "usp_3": mem_info.get("usp_3"),
                                "usp_4": mem_info.get("usp_4"),
                                "information": mem_info.get("information", []),
                                "discount": mem_info.get("discount", []),
                                "discount_validity": mem_info.get(
                                    "discount_validity", []
                                ),
                                "club_name": club_info.get("name"),
                                "timezone": club_info.get("timezone"),
                                "currency": club_info.get("currency"),
                                "club_address": club_info.get("address"),
                                "club_postal_code": club_info.get("postal_code"),
                                "club_city": club_info.get("city"),
                                "club_state": club_info.get("state"),
                                "club_country": club_info.get("country"),
                                "sports": mem_info.get("sports", []),
                                "removed": mem_info.get("removed", False),
                            }
                        )

        return memberships_return

    except Exception as e:
        utils.raise_exception(e=e)


async def get_membershipinfo_from_db(player_id: str):
    """Get a membershipinfo of a player from the database.

    Args:
        player_id (str): Player ID

    Returns:
        Dict: A membershipinfo document of the player from the database.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.membershipinfos].find_one(
            {"player_id": player_id}
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def add_membershipinfo_in_db(request_body: schemas.PlayerMembershipInfo):
    """Add a membershipinfo to the database.

    Args:
        request_body (schemas.PlayerMembershipInfo): membershipinfo Schema

    Returns:
        InsertOneResult: A MongoDB InsertOneResult object.
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.membershipinfos].insert_one(
            request_body.dict()
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def update_membershipinfo_in_db(
    membershipinfo_id: str, request_body: schemas.UpdatePlayerMembershipInfo
):
    """Update a membershipinfo in the database.

    Args:
        membershipinfo_id (str): membershipinfo ID
        request_body (schemas.UpdatePlayerMembershipInfo): membershipinfo Schema

    Returns:
        Dict: A membershipinfo document from the database.
    """

    try:
        return mongodb_client[DBInfo.database][
            CollInfo.membershipinfos
        ].find_one_and_update(
            {"_id": ObjectId(membershipinfo_id)},
            {"$set": request_body.dict(exclude_none=True)},
            return_document=ReturnDocument.AFTER,
        )
    except Exception as e:
        utils.raise_exception(e=e)


async def cancel_membership_by_player_in_db(
    request: Request, club_id: str, membership_id: str, player_id: str
):
    """Cancel a membership of a player in the database.

    Args:
        club_id (str): Club ID
        player_id (str): Player ID

    Return:
        UpdateResult: A MongoDB UpdateResult object.

    """

    try:
        # check if player is a member of the club
        player_membership = mongodb_client[DBInfo.database][
            CollInfo.player_membership
        ].find_one({"club_id": club_id, "player_id": player_id})

        # raise exception if player is not a member of the club
        assert player_membership, "Player is not a member of the club"
        assert player_membership.get("memberships", None), "Membership ID not found"
        # Get the list of memberships from the player's follower document
        memberships = player_membership.get("memberships", [])

        # Check if the membership to cancel exists in the player's memberships
        membership_found = False
        for membership in memberships:
            if membership.get("membership_id") == membership_id:
                membership_found = True
                break

        # If the membership to cancel was not found, raise an exception
        if not membership_found:
            utils.raise_exception(
                message=f"Player {player_id} is not a member of the club {club_id}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )
        membership_info = await database.get_membership_stripe_info(
            membership_id=membership_id
        )

        if membership_info and membership_info.get("type") == "Public":
            player_mongo_id = await database.get_player_mongo_id(player_id=player_id)
            assert player_mongo_id, "Player not found"

            sub_created_at = None
            # Check if end_datetime exists
            for item in memberships:
                if item["membership_id"] == membership_id:
                    assert (
                        item.get("end_datetime", None) is None
                    ), "You already cancelled the membership. Enjoy the perks until the subscription ends!"
                    subscription_id = membership.get("subscription_id", "")
                    subscription_info = await database.get_subscription_info(
                        subscription_id
                    )
                    assert (
                        subscription_info is not None
                    ), "No subscription info found. Could not remove membership."
                    sub_created_at = utils.UTC_to_ms(subscription_info.get("createdAt"))

            if (
                not membership_info.get("binding_period")
                or membership_info.get("binding_period", "") == "NO BINDING PERIOD"
            ):
                has_binding_period_passed = True
            else:
                has_binding_period_passed = (
                    await internal.check_has_binding_period_passed(
                        membership_info, subscription_info
                    )
                )

            if has_binding_period_passed:
                # cancel from stripe
                await external_endpoint.player_cancel_stripe_subscription_for_membership_with_auth(
                    jwt=str(request.headers.get("Authorization")),
                    stripe_price_id=membership_info.get("price_id"),
                    player_mongo_id=player_mongo_id.get("mongodb_id"),
                    club_id=club_id,
                )

            # Calculate end_datetime based on the membership period
            period = membership_info.get("period")
            assert period is not None, "Period not found in membership info."
            end_datetime = await internal.calculate_end_date(
                sub_created_at, int(time.time() * 1000), period.lower(), membership_info
            )

            # Update memberships list to set end_datetime for public memberships
            return mongodb_client[DBInfo.database][
                CollInfo.player_membership
            ].update_one(
                {
                    "club_id": club_id,
                    "player_id": player_id,
                    "memberships.membership_id": membership_id,
                },
                {"$set": {"memberships.$.end_datetime": end_datetime}},
            )
        else:
            return mongodb_client[DBInfo.database][
                CollInfo.player_membership
            ].update_one(
                {
                    "club_id": club_id,
                    "player_id": player_id,
                },
                {
                    "$pull": {  # Use $pull to remove an element from an array
                        "memberships": {"membership_id": membership_id}
                    },
                    "$set": {  # Set other fields to None or null as needed
                        "membership_id": None,
                        "payment_status": None,
                        "next_payment": None,
                        "subscription_id": None,
                    },
                },
            )

    except Exception as e:
        utils.raise_exception(e=e)


async def get_subscription_total_amount(
    club_id: str, start_datetime: int, end_datetime: int
):
    """Get subscription total amount between two  dates.

    Args:
        club_id (str): Club ID
        start_datetime (int): start datetime in milliseconds
        end_datetime (int): end datetime in milliseconds

    Return:
        int: total amount

    """

    try:
        start_date = datetime.fromtimestamp(start_datetime / 1000.0)
        end_date = datetime.fromtimestamp(end_datetime / 1000.0)
        # Perform the aggregation
        pipeline: List[Dict[str, Any]] = [
            {
                "$match": {
                    "clubId": club_id,
                    "status": "SUBSCRIPTION_SUCCESS",
                    "createdAt": {"$gte": start_date, "$lte": end_date},
                }
            },
            {"$group": {"_id": "$clubId", "totalAmount": {"$sum": "$amount"}}},
        ]

        # Execute the aggregation pipeline
        available_courts = list(
            mongodb_client[DBInfo.database][CollInfo.subscriptions].aggregate(pipeline)
        )

        total_subscription_amount = 0

        if len(available_courts):
            total_subscription_amount = available_courts[0].get("totalAmount", 0)

        return total_subscription_amount
    except Exception as e:
        utils.raise_exception(e=e)


async def create_club_player_memberships_if_not_exist(club_id: str, player_id: str):
    try:
        collection = mongodb_client[DBInfo.database][CollInfo.player_membership]
        existing_doc = collection.find_one({"club_id": club_id, "player_id": player_id})
        if not existing_doc:
            new_doc = {"club_id": club_id, "player_id": player_id, "memberships": []}
            collection.insert_one(new_doc)
    except Exception as e:
        utils.raise_exception(e=e)


async def add_club_player_membership(
    club_id: str, player_id: str, membership: schemas.MembershipDetail
):
    try:
        await create_club_player_memberships_if_not_exist(club_id, player_id)
        collection = mongodb_client[DBInfo.database][CollInfo.player_membership]

        # Retrieve the document to check existing memberships
        document = collection.find_one({"club_id": club_id, "player_id": player_id})

        # Check if the membership ID already exists in the memberships list
        if document:
            memberships = document.get("memberships", [])
            if any(
                m.get("membership_id") == membership.membership_id for m in memberships
            ):
                return {"message": "Membership already exists"}

        # Add the new membership to the memberships list
        update_result = collection.update_one(
            {"club_id": club_id, "player_id": player_id},
            {"$push": {"memberships": membership.dict()}},
        )
        if update_result.modified_count == 0:
            return {"message": "Failed to add membership to the document"}
        return {"message": "Membership added successfully"}
    except Exception as e:
        utils.raise_exception(e=e)


# Update a membership from memberships list of club_player_memberships collection
async def update_club_player_membership(
    club_id: str, player_id: str, updated_membership: schemas.MembershipDetail
):
    try:
        collection = mongodb_client[DBInfo.database][CollInfo.player_membership]

        # Ensure the document exists
        await create_club_player_memberships_if_not_exist(club_id, player_id)

        # Retrieve the document to check existing memberships
        document = collection.find_one({"club_id": club_id, "player_id": player_id})

        # Check if the membership ID exists in the memberships list
        if document:
            memberships = document.get("memberships", [])
            membership_exists = any(
                m.get("membership_id") == updated_membership.membership_id
                for m in memberships
            )
            if not membership_exists:
                raise Exception("Membership ID does not exist")

        # Update the membership in the memberships list
        update_result = collection.update_one(
            {
                "club_id": club_id,
                "player_id": player_id,
                "memberships.membership_id": updated_membership.membership_id,
            },
            {"$set": {"memberships.$": updated_membership.dict()}},
        )
        if update_result.modified_count == 0:
            raise Exception("Failed to update membership in the document")
        return {"message": "Membership updated successfully"}
    except Exception as e:
        utils.raise_exception(e=e)


# Delete a membership from memberships list of club_player_memberships collection
async def delete_club_player_membership(
    club_id: str, player_id: str, membership_id: str
):
    try:
        collection = mongodb_client[DBInfo.database][CollInfo.player_membership]

        # Ensure the document exists
        await create_club_player_memberships_if_not_exist(club_id, player_id)

        # Retrieve the document to check existing memberships
        document = collection.find_one({"club_id": club_id, "player_id": player_id})

        # Check if the membership ID exists in the memberships list
        if document:
            memberships = document.get("memberships", [])
            membership_exists = any(
                m.get("membership_id") == membership_id for m in memberships
            )

            if membership_exists:
                # Remove the membership from the memberships list
                update_result = collection.update_one(
                    {"club_id": club_id, "player_id": player_id},
                    {"$pull": {"memberships": {"membership_id": membership_id}}},
                )
                if update_result.modified_count == 0:
                    raise Exception("Failed to delete membership from the document")

        return {
            "message": "Membership deleted successfully, or membership did not exist"
        }
    except Exception as e:
        utils.raise_exception(e=e)


async def get_subscription_amount_by_membership(
    club_id: str, start_datetime: int, end_datetime: int
):
    """Get subscription total amount between two  dates.

    Args:
        club_id (str): Club ID
        start_datetime (int): start datetime in milliseconds
        end_datetime (int): end datetime in milliseconds

    Return:
        dict: total subscription amount for memberships

    """
    start_date = datetime.fromtimestamp(start_datetime / 1000.0)
    end_date = datetime.fromtimestamp(end_datetime / 1000.0)
    public_memberships = list(
        mongodb_client[DBInfo.database][CollInfo.memberships].find(
            {
                "club_id": club_id,
                "type": "Public",
                "removed": {"$ne": True},
                "start_date": {"$lte": end_datetime},
                "end_date": {"$gte": start_datetime},
            }
        )
    )
    membership_subscription_amount = {}
    membership_dict = {}
    membership_ids = []
    for membership in public_memberships:
        membership_subscription_amount[membership.get("name")] = 0
        membership_dict[str(membership["_id"])] = membership.get("name")
        membership_ids.append(str(membership["_id"]))
    pipeline: List[Dict[str, Any]] = [
        {"$match": {"memberships.membership_id": {"$in": membership_ids}}},
        {"$unwind": "$memberships"},
        {
            "$match": {
                "memberships.membership_id": {"$in": membership_ids},
                "memberships.start_datetime": {
                    "$gte": start_datetime,
                    "$lte": end_datetime,
                },
            }
        },
        {
            "$addFields": {
                "memberships.subscription_id": {
                    "$toObjectId": "$memberships.subscription_id"
                }
            }
        },
        {
            "$lookup": {
                "from": "subscriptions",
                "localField": "memberships.subscription_id",
                "foreignField": "_id",
                "as": "subscription_details",
            }
        },
        {"$unwind": "$subscription_details"},
        {
            "$match": {
                "subscription_details.createdAt": {"$gte": start_date, "$lte": end_date}
            }
        },
        {
            "$group": {
                "_id": "$memberships.membership_id",
                "totalAmount": {"$sum": "$subscription_details.amount"},
                "membershipDetails": {"$first": "$$ROOT"},
            }
        },
    ]
    results = list(
        mongodb_client[DBInfo.database][CollInfo.player_membership].aggregate(pipeline)
    )

    # Print the results
    for result in results:
        membership_name = membership_dict.get(result["_id"])
        membership_subscription_amount[membership_name] = result["totalAmount"]

    return membership_subscription_amount
