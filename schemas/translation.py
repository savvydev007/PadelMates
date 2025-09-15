from typing import List, Optional

from pydantic import BaseModel, root_validator

from CONSTANTS import TRANSLATION_TYPE


class TranslationDict(BaseModel):
    club_name: Optional[str] = "A club"
    activity_type: Optional[str] = "activity"
    numbers: Optional[List[str]] = []
    join_request: Optional[str] = "answered"
    membership_name: Optional[str] = ""
    lang: Optional[str] = "en"
    translation_type: TRANSLATION_TYPE

    @root_validator
    def check_language(cls, values):
        if values.get("lang", None) is None:
            values["lang"] = "en"
        return values
