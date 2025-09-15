import time

from pydantic import BaseModel, EmailStr, Field, PositiveInt

from CONSTANTS import JOIN_REQUEST_STATUS
from schemas.generic import ObjectIdStr


class InviteIn(BaseModel):
    """InviteIn model to validate the Invite data at creation.

    - club_id: invited by club id
    - membership_id: invited to that membership
    - player_email: Player Email Address
    - invited_at: timestamp
    - expire_at: timestamp
    - status: "pending" | "accepted" | "rejected"
    """

    club_id: str
    membership_id: ObjectIdStr
    player_email: EmailStr

    # current timestamp in milliseconds
    invited_at: PositiveInt = Field(default=int(time.time() * 1000), const=True)

    # 30 days after current timestamp in milliseconds: Days * Hours * Minutes * Seconds * Milliseconds
    expire_at: PositiveInt = Field(
        default=int((time.time() + 30 * 24 * 60 * 60) * 1000), const=True
    )
    status: JOIN_REQUEST_STATUS = Field(default="PENDING", const=True)

    class Config:
        schema_extra = {
            "example": {
                "club_id": "5f5c5e4d4b4a8d2c3e9a5f5c",
                "membership_id": "5f5c5e4d4b4a8d2c3e9a5f5c",
                "player_email": "player@email.com",
            }
        }
