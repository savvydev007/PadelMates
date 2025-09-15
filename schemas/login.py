from pydantic import BaseModel, EmailStr, SecretStr


class LoginCred(BaseModel):
    """Login Credentials model to validate the club or user credentials when logging in.

    - email: User email
    - password: User password
    """

    email: EmailStr
    password: SecretStr

    class Config:
        """Login Credentials model config."""

        schema_extra = {
            "example": {
                "email": "hamzaclub@gmail.com",
                "password": "123123",
            }
        }
