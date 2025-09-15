from fastapi import APIRouter, Depends, Query, status

import internal
import schemas
import utils
from log import LoggingRoute

# Initialize API Router
router = APIRouter(route_class=LoggingRoute)


@router.get(
    path="/",
    response_model=schemas.GetRewards,
    status_code=status.HTTP_200_OK,
)
async def get_info_of_all_rewards(
    club_id: str, current_user_uid: str = Depends(internal.get_current_user)
):
    """Get all rewards of a specific club."""

    return {
        "rewards": await internal.get_all_rewards_from_db(club_id=club_id),
    }


@router.get(path="/crud", response_model=schemas.Reward, status_code=status.HTTP_200_OK)
async def get_a_reward(
    reward_id: str, current_user_uid: str = Depends(internal.get_current_user)
):
    """Get details of a specific reward by reward id."""

    reward = await internal.get_a_reward_from_db(reward_id)

    if reward is None:
        utils.raise_exception(
            message=f"Reward Not Found with id: {reward_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return reward


@router.post(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_reward(
    request_body: schemas.Reward,
    user=Depends(internal.staff_check_for_my_club),
):
    await utils.user_auth(request_body.club_id, user)

    reward = await internal.add_reward_in_db(request_body)
    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Reward created successfully. ID: {reward.inserted_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "reward_id": str(reward.inserted_id),
        },
    }


@router.patch(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_reward(
    reward_id: str,
    request_body: schemas.UpdateReward,
    user=Depends(internal.staff_check_for_my_club),
):
    reward = await internal.update_reward_in_db(reward_id, request_body)
    if reward is None:
        utils.raise_exception(
            message=f"Reward Not Found with id: {reward_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Reward updated successfully for reward_id: {reward['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.delete(
    path="/crud",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def delete_reward(reward_id: str, user=Depends(internal.staff_check_for_my_club)):
    reward = await internal.remove_reward_from_db(reward_id)
    if reward is None:
        utils.raise_exception(
            message=f"Reward Not Found with id: {reward_id}",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )

    return {
        "status_code": status.HTTP_200_OK,
        "success": True,
        "message": f"Reward deleted successfully for reward_id: {reward['_id']}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
        },
    }


@router.get(
    path="/player",
    response_model=schemas.GetPlayersReward,
    status_code=status.HTTP_200_OK,
)
async def get_all_player_info_under_a_club(club_id: str):
    return {
        "players": await internal.get_player_info_of_followers_for_reward(
            club_id=club_id
        ),
    }


@router.get(
    path="/history",
    response_model=schemas.GetRewardHistories,
    status_code=status.HTTP_200_OK,
)
async def get_all_reward_histories(
    club_id: str = Query(example="rjLeihzwivTpZSYQ6QvbQdWYxG13"),
):
    """Get all reward histories of a specific club."""

    reward_histories = await internal.get_all_reward_histories_from_db(club_id=club_id)

    return {"histories": reward_histories, "total": len(reward_histories)}


@router.post(
    path="/purchase",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def purchase_a_reward(
    player_id: str,
    reward_id: str,
    club_id: str,
    user=Depends(internal.player_check),
):
    """Purchase a reward from a specific club."""

    history_info = await internal.purchase_a_reward_from_db(
        player_id=player_id, reward_id=reward_id, club_id=club_id
    )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": f"Reward purchased successfully for reward_id: {reward_id} by player_id {player_id}",
        "user": {
            "_id": user[0],
            "user_type": user[1]["user_type"],
            "history_id": history_info.inserted_id,
        },
    }


@router.get(
    path="/player_history",
    response_model=schemas.RewardPurchaseHistoryList,
    status_code=status.HTTP_200_OK,
)
async def get_player_reward_history(
    player_id: str,
    current_user_uid: str = Depends(internal.get_current_user),
):
    """Get all reward histories of a specific player."""

    reward_histories = await internal.get_player_reward_histories_from_db(
        player_id=player_id
    )

    return {"rewards": reward_histories}


@router.get(
    path="/reward_system",
    response_model=schemas.RewardSystem,
    status_code=status.HTTP_200_OK,
)
async def get_reward_system(
    club_id: str, current_user_uid: str = Depends(internal.get_current_user)
):
    try:
        # Retrieve reward system data from the database
        reward_system_data = await internal.get_reward_system_from_db(club_id=club_id)

        return reward_system_data

    except Exception as e:
        return utils.raise_exception(e=e)


@router.patch(
    path="/reward_system",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_200_OK,
)
async def update_reward_system(
    club_id: str,
    reward_system_update: schemas.RewardSystemUpdate,
    user=Depends(internal.staff_check_for_booking),
):

    # Checking user [Authentication]
    await utils.user_auth(club_id, user)

    try:

        # Define attributes to update and their corresponding values
        attributes_to_update = {
            "enable_reward_purchase": reward_system_update.activate,
            "provide_coins_for_club_activities": reward_system_update.activate,
            "provide_coins_for_location_activities": reward_system_update.activate,
        }

        # Update reward system attributes in the database
        await internal.update_reward_system_attributes(club_id, attributes_to_update)
        return {
            "status_code": status.HTTP_200_OK,
            "success": True,
            "message": f"Reward system updated successfully for club_id: {club_id}",
            "user": {
                "_id": user[0],
                "user_type": user[1]["user_type"],
            },
        }
    except Exception as e:
        return utils.raise_exception(e=e)
