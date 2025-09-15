from fastapi import APIRouter, status
from firebase_admin import auth

import database
import schemas
from internal import create_new_account, insert_new_club, insert_new_player

# Initialize API Router
router = APIRouter()


@router.post(
    path="/club",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def signup_club_with_email(
    request_body: schemas.ClubSignup,
):
    # Generate a unique short name for the club
    short_name = await database.generate_unique_short_name_with_name(
        name=request_body.name
    )
    request_body.short_name = short_name

    # Create a new account in Firebase Authentication
    club_record = await create_new_account(
        email=request_body.email, password=request_body.password
    )

    # Set the custom user claims for the club
    auth.set_custom_user_claims(club_record.uid, {"user_type": "CLUB"})

    # Insert the new club into the database
    created_club = await insert_new_club(
        request_body=request_body, club_record=club_record
    )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Club created successfully",
        "user": {"_id": created_club.inserted_id},
    }


@router.post(
    path="/player",
    response_model=schemas.POSTResponse,
    status_code=status.HTTP_201_CREATED,
)
async def signup_player_with_email(
    request_body: schemas.PlayerUserSignup,
):

    # Create a new account in Firebase Authentication
    player_record = await create_new_account(
        email=request_body.email, password=request_body.password
    )

    # Set the custom user claims for the player
    # auth.set_custom_user_claims(player_record.uid, {"user_type": "PLAYER"})

    # Insert the new player into the database
    created_player = await insert_new_player(
        request_body=request_body, player_record=player_record
    )

    return {
        "status_code": status.HTTP_201_CREATED,
        "success": True,
        "message": "Player created successfully",
        "user": {"_id": created_player.inserted_id, "firebaseUID": player_record.uid},
    }


# @router.post(
#     path="/player/{invite_id}",
#     response_model=schemas.POSTResponse,
#     status_code=status.HTTP_201_CREATED,
# )
# async def signup_player_with_email_and_invite_id(
#     invite_id: str, request_body: schemas.PlayerUserSignup
# ):
#     """Sign up a player with email and invite ID.

#     Args:
#         request_body (schemas.PlayerSignup): PlayerSignup
#         invite_id (str): Invite ID
#     """

#     if await check_invite_id(invite_id=invite_id, email=request_body.email):
#         response = await signup_player_with_email(request_body=request_body)
#         await update_invite_status(invite_id=invite_id, status="accepted")
#         # TODO: Add player to club membership

#         response["message"] = "User registration successful and invite code accepted"
#         return response

#     raise HTTPException(
#         status_code=400,
#         detail={
#             "message": "Invite code is invalid",
#             "path": "invite_id",
#         },
#     )
