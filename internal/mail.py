from datetime import datetime

import pytz
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

import utils
from configs import config_loader
from log import logger


async def generate_booking_cancel_mail(
    player_email: str, club_name: str, start_datetime: int
):
    # Hi.
    # Your booking at start_datetime has been canceled.
    # You will receive the refund within 10 to 14 days.
    #
    # Regards
    # Padel Mates

    try:
        # convert timestamp to datetime in string format YYYY-MM-DD HH:MM:SS timezone
        start_date = datetime.fromtimestamp(start_datetime / 1000).strftime(
            "%Y-%m-%d %H:%M:%S GMT"
        )

        email_content = f"""
            Hi,
            <br>
            Your booking at <strong>{club_name}</strong> on <strong>{start_date}</strong> has been canceled.
            <br>
            You will receive the refund within 10 to 14 days.
            <br>
            <br>
            Regards,
            <br>
            <strong>Padel Mates</strong>
            """

        return Mail(
            from_email=config_loader.send_grid_config.get("from_email"),
            to_emails=player_email,
            subject=f"Booking Canceled at {club_name}",
            html_content=await utils.get_email_body(email_content),
        )
    except Exception as e:
        logger.error("Send mail failed for booking cancel email")
        utils.raise_exception(e=e)


async def generate_booking_confirmation_mail(
    activity_start_datetime: int,
    activity_end_datetime: int,
    club_timezone: str,
    court_names: str,
    code_qt: str,
    player_name: str,
    player_email: str,
    payment_total_cost: str,
    payment_datetime: datetime,
    club_message: str,
    club_name: str,
    club_address: str = "",
    club_phone_number: str = "",
    club_email: str = "",
    club_organisation_no: str = "",
):
    # Hi.
    # Your booking at start_datetime has been confirmed.
    # Good luck.
    #
    # Regards
    # Padel Mates

    try:
        # "name": f"{datetime.fromtimestamp(request_body.start_datetime/1000, pytz.timezone(club_info['timezone'])).strftime('%a %d %b')} - {datetime.fromtimestamp(request_body.start_datetime/1000, pytz.timezone(club_info['timezone'])).strftime('%H:%M')} - {datetime.fromtimestamp(request_body.stop_datetime/1000, pytz.timezone(club_info['timezone'])).strftime('%H:%M')}",
        # with timezone convert timestamp to datetime in string format YYYY-MM-DD

        booked_date = datetime.fromtimestamp(
            activity_start_datetime / 1000, pytz.timezone(club_timezone)
        ).strftime("%Y-%m-%d")

        booked_duration = (
            datetime.fromtimestamp(
                activity_start_datetime / 1000, pytz.timezone(club_timezone)
            ).strftime("%H:%M")
            + " - "
            + datetime.fromtimestamp(
                activity_end_datetime / 1000, pytz.timezone(club_timezone)
            ).strftime("%H:%M")
        )

        # change timezone and convert to yyyy-mm-dd hh:mm:ss
        pay_datetime = ""
        if payment_datetime:
            pay_datetime = datetime.astimezone(
                payment_datetime, pytz.timezone(club_timezone)
            ).strftime("%Y-%m-%d %H:%M:%S")
        html_content = f"""
        <div style="font-family: Arial, sans-serif; background-color: #f0f0f0; margin: 0; padding: 0;">

    <table width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" style="border-collapse: collapse;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" border="0" style="border-collapse: collapse;">
                    <!-- Email Header -->
                    <tr>
                        <td bgcolor="#333333" style="padding: 20px 0; text-align: center; color: #ffffff; font-size: 24px; font-weight: bold;">
                            <!--Your Company Name -->
                        </td>
                    </tr>
                    <!-- Email Content -->
                    <tr>
                        <td bgcolor="#ffffff" style="padding: 20px;">
                            <h1>Hey {player_name}</h1>
                            <p>
            You have a booking at <strong>{club_name}</strong>.
            <br>
            <br>
            Date: {booked_date}
            <br>
            Time: {booked_duration}
            <br>
            Court Name: {court_names}
            <br>
            <br>
            Code for the facility: {code_qt}
            <br>
            Player: {player_name}
            <br>
            <hr>
            <h3>Payment</h3>
            Amount: {payment_total_cost}
            <br>
            <!--Payment Method: #Ask others if we can find payment method#
            <br> -->
            Payment Date: {pay_datetime}
            <br>
            <br>
            <hr>
            <h3>Cancellation Policy</h3>
            Cancellation against a service with fee is possible up to:
            <br>
            6 hours before the booked time for court bookings
            <br>
            12 hours before for matches and
            <br>
            24 hours before for tournaments and trainings.
            <br>
            <br>
            <hr>
            <h3>Message From {club_name}</h3>
            {club_message}
            <br>
            <br>
            <hr>
            <h3><strong>Contact {club_name}:</strong></h3>
            Address: {club_address}
            <br>
            Phone: {club_phone_number}
            <br>
            Email: {club_email}
            <br>
            Organisation Number: {club_organisation_no}

                    <!-- Email Footer -->
                    <tr>
                        <td bgcolor="#333333" style="padding: 20px 0; text-align: center; color: #ffffff; font-size: 14px;">
                            &copy; Padelmates. All rights reserved.
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>

</div>
            """
        return Mail(
            from_email=config_loader.send_grid_config.get("from_email"),
            to_emails=player_email,
            subject=f"Court Booked at {club_name}",
            html_content=await utils.get_email_body(html_content),
        )
    except Exception as e:
        logger.error("Send mail failed for booking confirmation email")
        utils.raise_exception(e=e)


async def send_mail(mail: Mail):
    """Send mail using sendgrid

    Args:
        mail (Mail): Mail object
    """

    try:
        sg = SendGridAPIClient(config_loader.send_grid_config.get("api_key"))
        response = sg.send(mail)
        assert response.status_code == 202, response.body
        return response

    except Exception as e:
        utils.raise_exception(e=e)


async def generate_cancelation_mail(
    player_email: str,
    username: str,
    club_name: str,
    activity_name: str,
    start_date: str,
    refund_type: str,
):
    """Generate cancelation mail for removed players and for all bookings that are about to expire and have less players than min no player"""

    refund_type = refund_type if refund_type else "MONEY"
    try:
        email_content = f"""
            <p>Hello {username},</p>

            <p>We regret to inform you that your booking has been canceled due to an insufficient number of participants.</p>

            <p>Booking Details:</p>

            <p>
              {club_name}<br />
              {activity_name}<br />
              {start_date}
            </p>

            <p><strong>Refund: </strong>If any payments made for this booking will be refunded in {refund_type} within 5-10 business days.</p>

            <p><strong>Assistance: </strong>If you have any questions or require further assistance regarding the cancellation or refund process, please do not hesitate to contact your club.</p>

            <p>
              Best regards,<br />
              {club_name}
            </p>
            """

        return Mail(
            from_email=config_loader.send_grid_config.get("from_email"),
            to_emails=player_email,
            subject=f"Booking Canceled at {club_name}",
            html_content=await utils.get_email_body(email_content),
        )
    except Exception as e:
        logger.error("Send mail failed for booking cancel email")
        utils.raise_exception(e=e)
