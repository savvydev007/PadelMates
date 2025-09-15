from firebase_admin import auth
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

import utils
from configs import config_loader
from CONSTANTS import CollInfo, DBInfo
from database import mongodb_client
from log import logger


async def verify_emaildb(_id: str):
    """Verify user email with the link sent to their email.

    Args:
        email (str): Email of the user.

    Raises:
        ValueError: If the user is not found.

    Returns:
        bool: True if the user is verified successfully else False.
    """

    userdb = mongodb_client[DBInfo.database][CollInfo.clubs].find_one({"_id": _id})
    if userdb is None:
        return {
            "message": "Could not find id in database.",
            "path": "api/internal/authentication/verify_phone_email.py",
        }

    email = userdb["email"]
    link = auth.generate_email_verification_link(email)
    email_content = f"""
        <strong>Hello {userdb["name"]}!</strong>
        <br>
        <br>
        Follow this link to verify your email address.
        <br>
        {link}
        <br>
        If you didn't ask to verify this address, you can ignore this email.
        <br>
        <br>
        <strong>Thanks,</strong>
        <br>
        <strong>Padelamtes-dev team.</strong>
        """
    message = Mail(
        from_email=config_loader.send_grid_config.get("from_email"),
        to_emails=email,
        subject="Email verification Link",
        html_content=await utils.get_email_body(email_content),
    )
    try:
        sg = SendGridAPIClient(config_loader.send_grid_config.get("api_key"))
        sg.send(message)
        return {
            "statusCode": 200,
            "success": True,
            "message": f"Verification email sent to {email}",
            "user": {"_id": _id},
        }
    except Exception as e:
        logger.error("Send mail failed for verify email")
        utils.raise_exception(e=e)


async def verify_phonedb():
    """Verify user phone with the code sent to their phone.

    Args:
        phone (str): Phone number of the user.

    Raises:
        ValueError: If the user is not found.

    Returns:
        bool: True if the phone number is verified successfully else False.

    """
    return True
