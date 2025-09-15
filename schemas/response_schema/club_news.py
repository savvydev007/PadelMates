from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from CONSTANTS import NEWS_TYPE


class News(BaseModel):
    """news model to add news data

    - title (str): Name of the news
    - content (str): Club_id of the club that the news belongs to
    - imageUrl (str): Info about the news
    - type (str): photo url of the news

    """

    title: Optional[str]
    content: Optional[str]
    imageUrl: Optional[str]
    type: Optional[NEWS_TYPE]
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


class GetNews(News):
    """Getnews model to get news data"""

    id: str

    class Config:
        """Getnews model config"""

        fields = {"id": {"alias": "_id"}}
        schema_extra = {
            "example": {
                "title": "asasd",
                "content": "<p>teat</p>",
                "imageUrl": "default_image_url.jpg",
                "type": "NEWS",
            }
        }
