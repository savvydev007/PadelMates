import time

from bson import ObjectId
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import EmailStr
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

import schemas
import utils
from configs import config_loader
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from log import logger


async def create_invite_id(invite: schemas.InviteIn):
    """Create invite id from invite data.

    Args:
        invite (schemas.InviteIn): InviteIn

    Returns:
        InsertOneResult
    """

    try:
        return mongodb_client[DBInfo.database][CollInfo.invites].insert_one(
            invite.dict()
        )

    except Exception as e:
        utils.raise_exception(e=e)


async def send_invite_with_apikey(
    invite_link: str, player_email: EmailStr, membership: schemas.MembershipInvite
):
    try:
        email_content = f"""
            <strong>Hi there!</strong>
            <br>
            <br>
            You have been invited to join a membership of <b>{membership.club_name}</b>. Please click on the attached link to join the membership.
            <br>
            <br><b>Membership Name:</b> {membership.name}
            <br><b>Discount:</b> {membership.discount}
            <br><b>Information:</b> {membership.information}
            <br>
            <br>
            <br>
            <a href="{invite_link}"><b>Join Club Membership</b></a>
            <br>{invite_link}
            <br>
            <br>
            <strong>Thanks!</strong>
            """
        message = Mail(
            from_email=config_loader.send_grid_config.get("from_email"),
            to_emails=player_email,
            subject="Invitation to join the Club Membership",
            html_content=await utils.get_email_body(email_content),
        )
        sg = SendGridAPIClient(config_loader.send_grid_config.get("api_key"))
        return sg.send(message)
    except Exception as e:
        logger.error("Send mail failed for send invite key")
        utils.raise_exception(e=e)


async def send_invite_with_smtp(invite_link: str, player_email: EmailStr):
    try:
        email_content = f"""
            <strong>Hi there!</strong>
            <br>
            <br>
            You have been invited to join the club membership. Please click on the link below to join the club membership.
            <br>
            <br>
            <a href="{invite_link}">Join Club Membership</a>
            <br>
            <br>
            <strong>Thanks!</strong>
            """
        message = MessageSchema(
            recipients=[player_email],
            subject="Invitation to join the Club Membership",
            body=await utils.get_email_body(email_content),
            subtype=MessageType.html,
        )

        fm = FastMail(
            ConnectionConfig(
                MAIL_USERNAME=config_loader.send_grid_config.get("username"),
                MAIL_PASSWORD=config_loader.send_grid_config.get("password"),
                MAIL_PORT=config_loader.send_grid_config.get("port"),
                MAIL_SERVER=config_loader.send_grid_config.get("server"),
                MAIL_STARTTLS=False,
                MAIL_SSL_TLS=True,
                MAIL_FROM=config_loader.send_grid_config.get("from_email"),
                USE_CREDENTIALS=True,
                VALIDATE_CERTS=True,
            )
        )
        await fm.send_message(message)
        return f"Email sent to {player_email} with invite link {invite_link}"
    except Exception as e:
        logger.error("Send mail failed for invitation to club membership")
        utils.raise_exception(e=e)


async def get_invite_info(invite_id: str):
    """Check if invite id and email exists in the system and did not expire.

    Args:
        invite_id (str): Invite ID
        email (EmailStr): Player Email Address

    Returns:
        bool: True if valid invite, False if not valid
    """

    try:
        if isinstance(invite_id, str) and len(invite_id) == 24 and invite_id.isalnum():
            invite = mongodb_client[DBInfo.database][CollInfo.invites].find_one(
                {"_id": ObjectId(invite_id), "status": "pending"},
                {"player_email": 1, "expire_at": 1},
            )

        email = (
            invite["player_email"]
            if invite is not None and invite["expire_at"] > int(time.time())
            else None
        )

    except Exception as e:
        utils.raise_exception(e=e)

    return email


async def update_invite_status(invite_id: str, status: str):
    # sourcery skip: move-assign-in-block, use-fstring-for-concatenation
    """Update invite status.

    Args:
        invite_id (str): Invite ID
        status (str): Invite Status
    """

    try:
        mongodb_client[DBInfo.database][CollInfo.invites].update_one(
            {"_id": ObjectId(invite_id)}, {"$set": {"status": status}}
        )
    except Exception as e:
        utils.raise_exception(e=e)
