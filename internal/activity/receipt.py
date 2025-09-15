import io
import random
import textwrap
import time
from datetime import datetime

import requests
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

import database
import internal
import utils
from CONSTANTS import VAT_PERCENTAGE_CURRENCY_BASED, CollInfo, DBInfo
from database import mongodb_client, pyrebase_app

# Define styles and constants
font_bold = "Helvetica-Bold"
font_regular = "Arial"
font_size_large = 20
font_size_regular = 11
margin = 50
line_height = 8
extra_height = 8


def generate_receipt_number():
    timestamp = int(time.time() * 1000)
    random_num = random.randint(0, 999999)
    receipt_number = f"{timestamp}{random_num}"
    return receipt_number


def milliseconds_to_date_and_time(milliseconds, timezone):
    club_milliseconds = utils.convert_utc_ms_to_timezone_ms(milliseconds, timezone)
    # Convert milliseconds to seconds
    seconds = club_milliseconds / 1000
    # Convert seconds to a datetime object
    date = datetime.utcfromtimestamp(seconds)

    # Format the date part as "Month day, year"
    formatted_date = date.strftime("%B %d, %Y")
    # Format the time part as "HH:MM" (24-hour format)
    formatted_time = date.strftime("%H:%M")
    return formatted_date, formatted_time


async def generate_receipt_club_info_and_player_info(
    c,
    club_info,
    activity_join_info,
    player_infos,
    currency,
    activity_description,
    receipt_no,
):
    activity_amount = str(activity_join_info.get("amount", "N/A"))
    # Add receipt title
    c.setFont(font_bold, font_size_large)
    c.drawString(margin, 750, "Receipt")

    # Add receipt details
    y = 750
    y -= font_size_regular + line_height + extra_height
    c.setFont(font_regular, font_size_regular)
    c.drawString(margin, y, f"Receipt No. {receipt_no}")
    y -= font_size_regular + line_height + 2 * extra_height
    c.setFont(font_bold, font_size_regular)
    c.drawString(margin, y, "Date:")
    y -= font_size_regular + line_height + extra_height

    # Add club information
    c.drawString(margin, y, "Club Info:")
    c.setFont(font_regular, font_size_regular)
    y -= font_size_regular + line_height + extra_height
    c.drawString(margin, y, club_info.get("name", ""))
    y -= font_size_regular + line_height
    c.drawString(margin, y, club_info.get("address", ""))
    y -= font_size_regular + line_height
    c.drawString(margin, y, club_info.get("country", ""))

    image_url = club_info.get("photo_url", "")
    if image_url:
        response = requests.get(image_url)
        if response.status_code == 200:
            image_data = response.content
            img = ImageReader(io.BytesIO(image_data))
            c.drawImage(img, 400, 650, width=100, height=100)

    c.setFont(font_bold, font_size_regular)
    # Add payer information
    y -= font_size_regular + line_height + 2 * extra_height
    c.drawString(margin, y, "Payer:")
    c.setFont(font_regular, font_size_regular)
    for player_info in player_infos:
        c.setFont(font_regular, font_size_regular)
        y -= font_size_regular + line_height
        c.drawString(margin, y, player_info.get("name"))

    c.setFont(font_bold, font_size_regular)
    y -= font_size_regular + line_height + extra_height
    c.drawString(margin, y, "Description")
    c.drawString(margin + 250, y, "Activity Type")
    c.drawString(margin + 400, y, "Amount")
    # Draw a line
    y -= 10
    c.line(margin, y, 550, y)
    y -= font_size_regular + line_height + extra_height
    c.setFont(font_regular, font_size_regular)
    c.drawString(margin + 250, y, activity_join_info.get("activity", "N/A"))
    c.drawString(margin + 400, y, f"{activity_amount} {currency}")
    # c.drawString(margin, y, activity_description)
    # Split the long text into multiple lines
    wrapped_lines = textwrap.wrap(activity_description, width=40)

    # Draw each line
    for line in wrapped_lines:
        c.drawString(margin, y, line)
        y -= font_size_regular + line_height

    return y


async def generate_offline_payment_info_of_player(
    c, y, payment_info, currency, fully_paid
):
    total_amount = 0
    if len(payment_info) > 0:
        c.setFont(font_bold, font_size_regular)
        # Add payer information
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, "Payment Info:")
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, "Payment Service")
        c.drawString(margin + 350, y, "Amount")
        # Draw a line
        y -= 10
        c.line(margin, y, 550, y)
        c.setFont(font_regular, font_size_regular)
        for service in payment_info:
            service_name = service.get("payment_service")
            amount = service.get("amount")
            y -= font_size_regular + line_height + extra_height
            c.drawString(margin, y, service_name)
            c.drawString(400, y, f"{amount} {currency}")
            total_amount += amount

    return y, total_amount


async def generate_receipt_pdf(
    club_id, activity_join_info, payment_info, fully_paid=False
):
    try:
        buffer = io.BytesIO()
        club_info = await database.get_club_full_info_from_db(club_id)
        currency = club_info.get("currency")
        club_timezone = club_info.get("timezone", "UTC")
        activity_record_id = activity_join_info.get("activity_record_id")
        activity_record = await database.get_activity_record_info_db(activity_record_id)
        if activity_record:
            start_date, start_time = milliseconds_to_date_and_time(
                activity_record.get("start_datetime"), club_timezone
            )
            end_date, end_time = milliseconds_to_date_and_time(
                activity_record.get("end_datetime"), club_timezone
            )
            activity_description = f"{activity_record.get('activity_type')} of {club_info.get('name')}: {start_date} {start_time}-{end_time}"
        else:
            activity_description = ""
        # Create a canvas for PDF generation
        c = canvas.Canvas(buffer, pagesize=letter)
        pdfmetrics.registerFont(TTFont("Arial", "fonts/Arial.ttf"))
        player_ids = activity_join_info.get("player_ids", [])
        if isinstance(player_ids, str):
            player_ids = [player_ids]

        player_infos = []
        for player in player_ids:
            player_infos.append(await internal.get_player_info(player))

        receipt_no = generate_receipt_number()
        y = await generate_receipt_club_info_and_player_info(
            c,
            club_info,
            activity_join_info,
            player_infos,
            currency,
            activity_description,
            receipt_no,
        )

        # Add payment service and amount rows
        y, total_amount = await generate_offline_payment_info_of_player(
            c, y, payment_info, currency, fully_paid
        )

        y -= 10
        c.line(margin, y, 550, y)
        # Add total row
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, "Total:")
        c.drawString(400, y, f"{total_amount} {currency}")

        fully_paid_str = "YES" if fully_paid else "NO"
        c.setFont(font_bold, font_size_regular)
        y -= font_size_regular + line_height
        c.drawString(margin, y, f"Fully Paid: {fully_paid_str}")

        # Save the PDF
        c.showPage()
        c.save()

        pdf_bytes = buffer.getvalue()
        public_url = await upload_file_and_get_url(pdf_bytes, f"{receipt_no}.pdf")
        return public_url
    except Exception as e:
        print("Error:", e)
        return None


async def upload_file_and_get_url(pdf_bytes, remote_path):
    try:
        storage = pyrebase_app.storage()
        # Upload file to Firebase Storage
        blob = storage.bucket.blob(remote_path)
        blob.upload_from_string(pdf_bytes, content_type="application/pdf")
        blob.make_public()
        return blob.public_url
    except Exception as e:
        print("Error:", e)
        return None


async def generate_combined_receipt_for_activity_records(
    activity_record_id, activity_record
):
    try:
        buffer = io.BytesIO()
        activity_amount = 0
        activity_joins = await database.get_activity_joins_info_list_of_activity_db(
            activity_record_id
        )
        if not activity_joins:
            return None
        club_id = activity_record.get("club_id")
        club_info = await database.get_club_full_info_from_db(club_id)
        country = club_info.get("country", "")
        currency = club_info.get("currency")
        club_timezone = club_info.get("timezone", "UTC")
        start_date, start_time = milliseconds_to_date_and_time(
            activity_record.get("start_datetime"), club_timezone
        )
        end_date, end_time = milliseconds_to_date_and_time(
            activity_record.get("end_datetime"), club_timezone
        )
        activity_description = f"{activity_record.get('activity_type')} of {club_info.get('name')}: {start_date} {start_time}-{end_time}"
        court_id = activity_record.get("court_ids")[0]
        court_info = await internal.get_court_info(court_id)
        court_name = court_info.get("name")
        activity_type = activity_record.get("activity_type")
        activity = await database.get_activity_info_db(
            activity_record.get("activity_id"), activity_type
        )
        if activity:
            if activity_type in ["Book Court", "Match"]:
                activity_amount = activity.get("total_price", 0)
            if activity_type in ["Tournament", "Training"]:
                activity_amount = activity.get("payment_per_person", 0)

        # Create a canvas for PDF generation
        c = canvas.Canvas(buffer, pagesize=letter)
        pdfmetrics.registerFont(TTFont("Arial", "fonts/Arial.ttf"))
        # Define styles and constants

        # Add receipt title
        c.setFont(font_bold, font_size_large)
        c.drawString(margin, 750, "Receipt")

        receipt_no = generate_receipt_number()
        # Add receipt details
        y = 750
        y -= font_size_regular + line_height + extra_height
        c.setFont(font_regular, font_size_regular)
        c.drawString(margin, y, f"Receipt No. {receipt_no}")
        y -= font_size_regular + line_height + 2 * extra_height
        c.setFont(font_bold, font_size_regular)
        c.drawString(margin, y, "Date:")
        y -= font_size_regular + line_height + extra_height

        # Add club information
        c.drawString(margin, y, "Club Info:")
        c.setFont(font_regular, font_size_regular)
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, club_info.get("name", ""))
        y -= font_size_regular + line_height
        c.drawString(margin, y, club_info.get("address", ""))
        y -= font_size_regular + line_height
        c.drawString(margin, y, club_info.get("country", ""))
        y -= font_size_regular + line_height
        c.drawString(margin, y, f"Court Name: {court_name}")
        image_url = club_info.get("photo_url", "")
        if image_url:
            response = requests.get(image_url)
            if response.status_code == 200:
                image_data = response.content
                img = ImageReader(io.BytesIO(image_data))
                c.drawImage(img, 450, 650, width=100, height=100)

        c.setFont(font_bold, font_size_regular)
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, "Description")
        c.drawString(margin + 250, y, "Activity Type")
        c.drawString(margin + 400, y, "Amount")
        # Draw a line
        y -= 10
        c.line(margin, y, 550, y)
        y -= font_size_regular + line_height + extra_height
        c.setFont(font_regular, font_size_regular)
        c.drawString(margin + 250, y, activity_record.get("activity_type", "N/A"))
        c.drawString(margin + 400, y, f"{activity_amount} {currency}")
        # Split the long text into multiple lines
        wrapped_lines = textwrap.wrap(activity_description, width=40)

        # Draw each line
        for line in wrapped_lines:
            c.drawString(margin, y, line)
            y -= font_size_regular + line_height

        c.setFont(font_bold, font_size_regular)
        # Add payer information
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, "Payment Info:")
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, "Player Name")
        c.drawString(margin + 250, y, "Payment Service")
        c.drawString(margin + 400, y, "Amount")
        y -= 10
        c.line(margin, y, 550, y)
        c.setFont(font_regular, font_size_regular)
        y, total_amount, online_amount = await add_combined_payment_info_in_receipt(
            c,
            activity_record_id,
            currency,
            activity_joins,
            y,
        )
        y -= 10
        c.line(margin, y, 550, y)
        # Add total row
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, "Total:")
        c.drawString(450, y, f"{total_amount} {currency}")
        if country.lower() != "kuwait":
            vat_percentage = VAT_PERCENTAGE_CURRENCY_BASED.get(currency, 6)
            vat = (online_amount * vat_percentage) / 100
            y -= font_size_regular + line_height + extra_height
            c.drawString(margin, y, f"Total included VAT ({vat_percentage}%) ")
            c.drawString(
                margin + 300,
                y,
                f"{total_amount} {currency} (Of which VAT is {vat} {currency})",
            )
        # Save the PDF
        c.showPage()
        c.save()

        pdf_bytes = buffer.getvalue()
        public_url = await upload_file_and_get_url(pdf_bytes, f"{receipt_no}.pdf")
        return public_url
    except Exception:
        utils.raise_exception(
            message="Receipt Can not be generated.",
            path=f"{utils.pathlib.Path(__file__).absolute()}:{utils.sys._getframe().f_lineno}",
        )


async def add_combined_payment_info_in_receipt(
    c,
    activity_record_id,
    currency,
    activity_joins,
    y,
):
    total_amount = 0
    online_amount = 0
    line = 0
    paid = False
    for activity_join in activity_joins:
        if activity_join.get("join_request") != "ACCEPTED":
            continue
        player_ids = activity_join.get("player_ids", [])
        if isinstance(player_ids, str):
            player_ids = [player_ids]
        player_infos = []
        for player_id in player_ids:
            if player_id.startswith("__lock_slot__"):
                player_data = {
                    "_id": player_id,
                    "name": player_id[18:],
                    "mongodb_id": player_id,
                }
                player_infos.append(player_data)
            else:
                player_data = await database.get_player_user_info_db(player_id)
                if player_data:
                    player_infos.append(player_data)
        line += 1
        y -= line_height
        first_line = y
        payment_info = activity_join.get("payment_info")
        if payment_info and activity_join.get("fully_paid"):
            paid = True
            c.setFont(font_regular, font_size_regular)
            for service in payment_info:
                service_name = service.get("payment_service")
                amount = service.get("amount")
                y -= line_height + extra_height
                c.drawString(margin + 250, y, service_name)
                c.drawString(margin + 400, y, f"{amount} {currency}")
                total_amount += amount

        if activity_join.get("payment_status") == "PAYMENT_SUCCESS":
            for player_info in player_infos:
                transactions = list(
                    mongodb_client[DBInfo.database][CollInfo.transactions].find(
                        {
                            "sourceId": activity_record_id,
                            "userId": str(player_info.get("mongodb_id")),
                            "status": "PAYMENT_SUCCESS",
                        }
                    )
                )
                if transactions:
                    paid = True
                    for transaction in transactions:
                        amount = transaction.get("amount")
                        y -= line_height + extra_height
                        c.drawString(margin + 250, y, "Online Payment")
                        c.drawString(margin + 400, y, f"{amount} {currency}")
                        total_amount += amount
                        if not transaction.get("credit_history"):
                            online_amount += amount
        temp_line = first_line
        if paid:
            c.drawString(margin, first_line - line_height - extra_height, f"{line}.")
            for player_info in player_infos:
                c.setFont(font_regular, font_size_regular)
                temp_line -= line_height + extra_height
                c.drawString(margin + 20, temp_line, player_info.get("name"))
        y = min(temp_line, y)
    return y, total_amount, online_amount


async def generate_combined_receipt_of_each_player_pdf(
    club_id, activity_join_info, payment_info, fully_paid=False
):
    try:
        buffer = io.BytesIO()
        club_info = await database.get_club_full_info_from_db(club_id)
        currency = club_info.get("currency")
        club_timezone = club_info.get("timezone", "UTC")
        activity_record_id = activity_join_info.get("activity_record_id")
        activity_record = await database.get_activity_record_info_db(activity_record_id)
        if activity_record:
            start_date, start_time = milliseconds_to_date_and_time(
                activity_record.get("start_datetime"), club_timezone
            )
            end_date, end_time = milliseconds_to_date_and_time(
                activity_record.get("end_datetime"), club_timezone
            )
            activity_description = f"{activity_record.get('activity_type')} of {club_info.get('name')}: {start_date} {start_time}-{end_time}"
        else:
            activity_description = ""
        # Create a canvas for PDF generation
        c = canvas.Canvas(buffer, pagesize=letter)
        pdfmetrics.registerFont(TTFont("Arial", "fonts/Arial.ttf"))
        player_ids = activity_join_info.get("player_ids", [])
        if isinstance(player_ids, str):
            player_ids = [player_ids]

        player_infos = []
        for player_id in player_ids:
            if player_id.startswith("__lock_slot__"):
                player_data = {
                    "_id": player_id,
                    "name": player_id[18:],
                    "mongodb_id": player_id,
                }
                player_infos.append(player_data)
            else:
                player_data = await database.get_player_user_info_db(player_id)
                if player_data:
                    player_infos.append(player_data)

        receipt_no = generate_receipt_number()
        y = await generate_receipt_club_info_and_player_info(
            c,
            club_info,
            activity_join_info,
            player_infos,
            currency,
            activity_description,
            receipt_no,
        )

        # Add payment service and amount rows
        y, total_amount = await generate_offline_payment_info_of_player(
            c, y, payment_info, currency, fully_paid
        )

        if activity_join_info.get("payment_status") == "PAYMENT_SUCCESS":
            for player_info in player_infos:
                transactions = list(
                    mongodb_client[DBInfo.database][CollInfo.transactions].find(
                        {
                            "sourceId": activity_record_id,
                            "userId": str(player_info.get("mongodb_id")),
                            "status": "PAYMENT_SUCCESS",
                        }
                    )
                )
                if transactions:
                    for transaction in transactions:
                        amount = transaction.get("amount")
                        y -= line_height + extra_height
                        c.drawString(margin, y, "Online Payment")
                        c.drawString(400, y, f"{amount} {currency}")
                        total_amount += amount

        y -= 10
        c.line(margin, y, 550, y)
        # Add total row
        y -= font_size_regular + line_height + extra_height
        c.drawString(margin, y, "Total:")
        c.drawString(400, y, f"{total_amount} {currency}")

        # Save the PDF
        c.showPage()
        c.save()

        pdf_bytes = buffer.getvalue()
        public_url = await upload_file_and_get_url(
            pdf_bytes, f"combined_{receipt_no}.pdf"
        )
        return public_url
    except Exception as e:
        print("Error:", e)
        return None
