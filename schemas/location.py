from typing import List, Optional

from pydantic import BaseModel, EmailStr

from .club import ClubLocation


class GETNonRegClubLocations(BaseModel):

    id: Optional[str]
    gameType: Optional[str]
    name: Optional[str]
    phone: Optional[str]
    email: Optional[EmailStr]
    website: Optional[str]
    address: Optional[str]

    placeId: Optional[str]
    openingHours: Optional[List[str]] = []
    rating: Optional[float]

    lat: Optional[str]
    long: Optional[str]
    loc: Optional[ClubLocation]

    class Config:
        """Follower model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "_id": "5f96913babe8b4fbacdbb45c",
                "gameType": "badminton",
                "name": "Padel club Usera",
                "phone": "",
                "email": "",
                "website": "",
                "address": "Calle del Corindón, 7-3, 28041 Madrid, Spanien",
                "placeId": "ChIJ15UpXbqwj4ARYUHDktWcQEA",
                "openingHours": [
                    "Monday: 6:00 AM - 10:00 PM",
                    "Tuesday: 6:00 AM - 10:00 PM",
                    "Wednesday: 6:00 AM - 10:00 PM",
                    "Thursday: 6:00 AM - 10:00 PM",
                    "Friday: 6:00 AM - 10:00 PM",
                    "Saturday: 6:00 AM - 10:00 PM",
                    "Sunday: 6:00 AM - 10:00 PM",
                ],
                "rating": 0,
                "lat": "40.367259",
                "long": "-3.689950",
                "loc": {"type": "Point", "coordinates": [-3.68995, 40.367259]},
            }
        }
