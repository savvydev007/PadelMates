from typing import List, Optional

from pydantic import BaseModel

from schemas.generic import ObjectIdStr


class PostAddPlayerInTeam(BaseModel):
    playerId: ObjectIdStr
    isAdmin: bool
    profilePic: Optional[str]
    profilePicThumb: Optional[str]
    name: Optional[str]
    personalNumber: Optional[str]
    email: Optional[str]
    phoneNumber: Optional[str]

    class Config:
        schema_extra = {
            "example": {"playerId": "652918664c0f2f3389dea686", "isAdmin": False}
        }


class UpdateTeam(BaseModel):
    teamName: str
    players: Optional[List[Optional[PostAddPlayerInTeam]]]

    class Config:
        schema_extra = {
            "example": {
                "teamName": "team name",
                "players": [
                    {
                        "playerId": "652918664c0f2f3389dea686",
                        "profilePic": "",
                        "profilePicThumb": "",
                        "name": "M Tanvir Ahmed Rasel",
                        "email": "tanvir@padelmates.se",
                        "phoneNumber": "12122",
                        "isAdmin": True,
                    },
                    {
                        "playerId": "601ba866fbb04c00045c4225",
                        "profilePic": "https://lh3.googleusercontent.com/a-/AOh14Gj6P58O3rzWNYwkKDmdzkvWNmakAOL-bZ0gt_J6=s96-c",
                        "profilePicThumb": "",
                        "name": "Petter EH",
                        "email": "petter.hamrin@gmail.com",
                        "phoneNumber": "0704084872",
                        "isAdmin": False,
                    },
                ],
            }
        }
