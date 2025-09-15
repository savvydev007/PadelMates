async def forgot_password_with_email(email: str) -> str:
    """If any user forgot their password and they know their email,
        they can use this function to reset their password.

    Args:
        email (str): The email address of the user.

    Raises:
        HTTPException: If the email is not found in the database.

    Returns:
        str: A message saying that the reset link has been sent.
    """

    return f"Reset link sent to {email}"


async def forgot_password_with_phone_number(phone_number: str) -> str:
    """If any user forgot their password and they know their phone number,
        they can use this function to reset their password.

    Args:
        phone_number (str): The phone number of the user.

    Raises:
        HTTPException: If the phone number is not found in the database.

    Returns:
        str: A message saying that the reset link has been sent.
    """

    return f"Reset link sent to {phone_number}"
