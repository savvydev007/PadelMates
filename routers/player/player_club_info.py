from typing import List

from bson.objectid import ObjectId
from fastapi import APIRouter, Depends, Query, status

import database
import internal
import schemas
import utils
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/crud", response_model=schemas.PlayerClubInfo, status_code=status.HTTP_200_OK
)
async def get_club_info_for_player(
    club_id: str = Query(example="JzFpAiiSDHbasC6YzxFsiO0kQ0S2"),
    player_id: str = Query(example="uGJn40Ymk1ZcVWRyJONrOxVWFq82"),
    # _: str = Depends(internal.get_current_user),
):
    # if club_id is object_id then search location
    # elif club_id is firebaseuid search with club_id
    # elif short_name and club_id is not provided then search with club short name

    search_location: bool = ObjectId.is_valid(club_id)
    search_with_club_id: bool = bool(club_id and not search_location)

    if search_location:
        club_info = await database.get_club_info_with_location_id_db(
            location_id=str(club_id)
        )
        if not club_info:
            center = await database.get_non_reg_club_location_name(
                location_id=str(club_id)
            )
            if not center:
                utils.raise_exception(
                    message=f"Center with center_id: {club_id} does not exist"
                )

            center["_id"] = str(center["_id"])

            # mongodb_id to query favoritecenters for non-registered clubs
            mongodb_id = await database.get_player_user_mongodb_id(player_id=player_id)
            if not mongodb_id:
                utils.raise_exception(
                    message=f"Player with player_id: {player_id} does not exist",
                    path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
                )

            mongodb_id = mongodb_id.get("_id", None)

            # print(f"mongodb_id: {mongodb_id}")

            # check if center is favourite center of player
            is_favourite = mongodb_client[DBInfo.database][
                CollInfo.favoritecenters
            ].find_one({"centerId": center["_id"], "userId": mongodb_id}, {"_id": 0})

            center["following"] = bool(is_favourite)
            return center
    elif search_with_club_id:
        club_info = await internal.get_club_info_from_db(str(club_id))
        # Checking if club exists in database
        if not club_info:
            utils.raise_exception(
                message=f"Club with club_id: {club_id} does not exist"
            )

    follower_info = await internal.get_status_info_of_a_follower_from_db(
        request_body=schemas.Follower(club_id=club_info.get("_id"), player_id=player_id)
    )

    try:
        del follower_info["_id"]
        if "updatedAt" in club_info:
            del club_info["updatedAt"]
        club_info["next_reward_coin"] = (
            None
            if follower_info["club_coin"] is None
            else await internal.get_next_reward_coins(
                club_id=follower_info["club_id"],
                club_coin=follower_info["club_coin"],
            )
        )
        return schemas.PlayerClubInfo(**club_info, **follower_info)

    except Exception as e:
        utils.raise_exception(e=e)

    utils.raise_exception(
        message="Either club_id or club_short_name must be provided",
        path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
    )


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_status_info_of_a_follower(
    request_body: schemas.UpdatePlayerClubStatus,
    club_id: str = Query(example="JzFpAiiSDHbasC6YzxFsiO0kQ0S2"),
    player_id: str = Query(example="uGJn40Ymk1ZcVWRyJONrOxVWFq82"),
    user=Depends(internal.player_check),
):  # sourcery skip: remove-redundant-if
    # flake8: noqa: C901

    # non-registered club
    if ObjectId.is_valid(club_id):
        # get the center from db
        center = await database.get_non_reg_club_location_name(location_id=club_id)

        if not center:
            utils.raise_exception(
                message=f"Center with center_id: {club_id} does not exist"
            )

        center["_id"] = str(center["_id"])
        center_id = center["_id"]
        center_name = center["name"]

    # registered club
    else:
        # update status info of a follower in db
        status_info = await internal.update_status_info_of_a_follower_in_db(
            club_id=club_id, player_id=player_id, request_body=request_body
        )
        if status_info is None:
            utils.raise_exception(
                message=f"Could Not Update Status Info for club_id: {club_id} and player_id: {player_id}",
                path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
            )

        # get club info to also update favourites collection
        club = await database.get_club_full_info_from_db(id=club_id)

        if not club:
            utils.raise_exception(
                message=f"Club with club_id: {club_id} does not exist"
            )

        if club["location_id"] is None:
            utils.raise_exception(
                message=f"Club with club_id: {club_id} does not have a location_id"
            )

        center_id = club["location_id"]
        center_name = club["name"]

    # mongodb_id to query favoritecenters for non-registered clubs
    mongodb_id = await database.get_player_user_mongodb_id(player_id=player_id)
    mongodb_id = mongodb_id.get("_id", None)

    # check if center is favourite center of player
    is_favourite = mongodb_client[DBInfo.database][CollInfo.favoritecenters].find_one(
        {"centerId": center_id, "userId": mongodb_id}, {"_id": 0}
    )

    # if not following, delete from favoritecenters
    if request_body.following is not None and request_body.following is False:
        if is_favourite:
            mongodb_client[DBInfo.database][CollInfo.favoritecenters].delete_one(
                {"centerId": center_id, "userId": mongodb_id}
            )

    # if following
    elif request_body.following is not None and request_body.following is True:
        # if following and not found favourite center, insert into favoritecenters
        if not is_favourite:
            favourite_center = schemas.FavouriteCenter(
                centerId=center_id,
                centerName=center_name,
                userId=mongodb_id,
            )

            # if notification is not None, update notification settings
            if request_body.notification is not None:
                # if notification status is False, set showMatches and showTournaments to False
                if request_body.notification.status is True:
                    favourite_center.showMatches = request_body.notification.match_post
                    favourite_center.showTournaments = (
                        request_body.notification.tournament_post
                    )

                elif request_body.notification.status is False:
                    favourite_center.showMatches = False
                    favourite_center.showTournaments = False

            # insert into favoritecenters
            try:
                mongodb_client[DBInfo.database][CollInfo.favoritecenters].insert_one(
                    favourite_center.dict()
                )
            except Exception as e:
                utils.raise_exception(e=e)

        # if following and found favourite center, update notification settings
        elif is_favourite and request_body.notification is not None:
            # if notification status is True, set showMatches and showTouranments according to request body
            if request_body.notification.status is True:
                showMatches = request_body.notification.match_post
                showTournaments = request_body.notification.tournament_post

            # if notification status is False, set showMatches and showTournaments to False
            else:
                showMatches = False
                showTournaments = False

            try:
                mongodb_client[DBInfo.database][CollInfo.favoritecenters].update_one(
                    {"centerId": center_id, "userId": mongodb_id},
                    {
                        "$set": {
                            "showMatches": showMatches,
                            "showTournaments": showTournaments,
                        }
                    },
                )
            except Exception as e:
                utils.raise_exception(e=e)

    # if notification is not None, update notification settings
    elif request_body.notification is not None:
        if is_favourite:
            mongodb_client[DBInfo.database][CollInfo.favoritecenters].update_one(
                {"centerId": center_id, "userId": mongodb_id},
                {
                    "$set": {
                        "showMatches": request_body.notification.match_post,
                        "showTournaments": request_body.notification.tournament_post,
                    }
                },
            )
        else:
            utils.raise_exception(
                message=f"Failed to UPDATE as center with center_id: {club_id} is not a favourite center of player with player_id: {player_id}"
            )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Status Info updated successfully for club_id: {club_id} and player_id: {player_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.get(
    path="/following_clubs",
    response_model=schemas.PlayerFollowingClubList,
    status_code=status.HTTP_200_OK,
)
async def get_clubs_followed_by_player(
    latitude: float = Query(example=12.9716, gte=-90, lte=90),
    longitude: float = Query(example=77.5946, gte=-180, lte=180),
    player_id: str = Query(example="uGJn40Ymk1ZcVWRyJONrOxVWFq82"),
    current_user_uid: str = Depends(internal.get_current_user),
):
    following_clubs = await internal.get_clubs_followed_by_player_from_db(
        player_id=player_id, latitude=latitude, longitude=longitude
    )

    return {"following_clubs": following_clubs}


@router.get(
    path="/following_club_coins",
    response_model=List[schemas.FollowingClubCoinInfo],
    status_code=status.HTTP_200_OK,
)
async def get_following_club_coins(
    player_id: str = Query(example="B4uEFjXmoocZqcxiyq2gnQ9X3u72"),
    # current_user_uid: str = Depends(internal.get_current_user),
):
    return await internal.get_following_club_coins_info(player_id)
