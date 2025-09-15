from datetime import datetime, timezone

from dateutil.relativedelta import relativedelta

import database
import schemas
import utils


# Function to create a new credit package for a club
async def buy_credit_by_player(
    credit_package_id: str,
    transaction_id: str,
    player_id: str,
):
    """
    Perform the purchase of credits by a player.

    Args:
        credit_package_id (str): The ID of the credit package.
        transaction_id (str): The ID of the transaction associated with the purchase.
        player_id (str): The ID of the player making the purchase.

    Returns:
        dict: A dictionary containing information about the transaction and updated credits.

    """
    credit_package = await database.get_credit_package_db(
        credit_package_id=credit_package_id
    )

    transaction = await database.get_transaction_info_of_credit_package(
        transaction_id=transaction_id, source_id=credit_package_id
    )

    player_info = await database.get_player_user_info_db(player_id=player_id)

    try:
        assert credit_package, "Credit package not found"
        assert transaction, "Transaction not found"
        assert transaction.get("status") in [
            "PAYMENT_SUCCESS",
            "PAYMENT_HOLD",
        ], "Transaction status does not match with 'PAYMENT_SUCCESS' or 'PAYMENT_HOLD'"

        club_credits = schemas.ClubCredits(
            club_id=credit_package.get("club_id"),
            player_id=player_id,
            player_name=player_info.get("name"),
            player_email=player_info.get("email"),
            credit_package_id=credit_package_id,
            credit_package_title=credit_package.get("title"),
            type="PURCHASED",
            purchased_price=credit_package.get("price"),
            expire_at=datetime.now(timezone.utc)
            + relativedelta(months=credit_package.get("period", 0)),
            purchased_credits=credit_package.get("credit", 0),
            remaining_credits=credit_package.get("credit", 0),
        )

    except Exception as e:
        utils.raise_exception(e=e)

    club_credits_created = await database.create_club_credits_db(
        club_credits_dict=club_credits.dict()
    )

    try:
        assert club_credits_created, "Credit was not added to the player"

        return {
            "club_credits_id": club_credits_created.inserted_id,
        }

    except Exception as e:
        utils.raise_exception(e=e)
