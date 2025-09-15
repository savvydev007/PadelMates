import json
from os import path
from typing import Any, Dict

import utils

# Config file paths
translation_file = path.join("utils", "translation.json")


class WebPortalTranslation:
    """Translation for Web Portal"""

    def __init__(self):
        """Initialize the WebPortalTranslation class."""

        self.translation_doc = self.load_file(translation_file)

    def load_file(self, translation_file_path) -> Dict[str, Any]:
        """Load the translation file.

        Args:
            config_path (str): Path to the translation file

        Returns:
            Dict[str, str]: Translations

        """

        with open(
            file=translation_file_path, mode="r", encoding="utf-8"
        ) as translation_file:
            translations: Dict[str, Any] = json.load(translation_file)

        return translations

    def translate(self, translation_dict):
        """Get translation given proper information.

        Args:
            translation_dict (str): dictionary containing keys.
            dictKeys: CLUB_NAME
                      ACTIVITY_TYPE
                      NUMBER_1
                      JOIN_REQUEST
                      translation_type

            JsonKeys: ACTIVITY_TYPE -> match, training, tournament, booking, activity
                      JOIN_REQUEST -> accepted, rejected
                      REMOVE_PLAYER_FROM_ACTIVITY -> CLUB_NAME, ACTIVITY_TYPE
                      PLAYER_REFUNDED_SUCCESSFULLY
                      SPOT_AVAILABLE -> NUMBER_1, ACTIVITY_TYPE
                      UPDATE_JOIN_REQUEST -> CLUB_NAME, JOIN_REQUEST, ACTIVITY_TYPE
                      ACTIVITY_FULL -> ACTIVITY_TYPE
                      INVITE_PLAYER -> CLUB_NAME, ACTIVITY_TYPE

        Returns:
            str

        """
        try:
            info = self.translation_doc[translation_dict["translation_type"]]

            if translation_dict["translation_type"] == "default":
                return self.translation_doc["ERROR"]
            message = info[translation_dict["lang"]]
            for item in info["variables"]:
                if item == "NUMBERS":
                    for number in translation_dict[item.lower()]:
                        message = message.replace(f"${item}$", str(number), 1)
                if item in ["ACTIVITY_TYPE", "JOIN_REQUEST"]:
                    temp = translation_dict[item.lower()].lower()
                    if temp in self.translation_doc[item]:
                        translation_dict[item.lower()] = self.translation_doc[item][
                            temp
                        ][translation_dict["lang"]]
                    else:
                        temp = list(self.translation_doc[item].keys())[-1]
                        translation_dict[item.lower()] = self.translation_doc[item][
                            temp
                        ][translation_dict["lang"]]

                if item.lower() not in translation_dict.keys() or translation_dict[
                    item.lower()
                ] in ["default"]:
                    return self.translation_doc["ERROR"]

                message = message.replace(
                    f"${item}$", str(translation_dict[item.lower()])
                )
                message = message.replace(message[0], message[0].upper(), 1)

            return message
        except Exception as e:
            utils.raise_exception(e=e)


def activity_notification_translate(translation_dict):
    """Custom translation function for activity notifications."""
    try:
        # Check if all required keys are present
        required_keys = [
            "translation_type",
            "lang",
            "activity_type",
            "date",
            "club_name",
            "court_name",
        ]
        for key in required_keys:
            if key not in translation_dict:
                raise ValueError(f"Missing key in translation_dict: {key}")

        # Access translation data
        translation_type = translation_dict["translation_type"]
        info = translator.translation_doc.get(translation_type)
        if not info:
            raise ValueError(f"Translation type '{translation_type}' not found")

        # Retrieve translation message for the notification type
        notification_type = translation_dict["activity_type"]
        notification_info = translator.translation_doc["NOTIFICATION"].get(
            translation_dict["activity_type"]
        )
        if not notification_info:
            raise ValueError(
                f"Translation for notification type '{notification_type}' not found"
            )

        # Retrieve translation message for the language
        lang = translation_dict["lang"]
        message = notification_info.get(lang)
        if not message:
            raise ValueError(f"Translation for language '{lang}' not found")

        # Replace variables in the message
        for item in ["date", "club_name", "court_name"]:
            if item in translation_dict:
                message = message.replace(f"${item}$", str(translation_dict[item]))

        # Capitalize first letter of message
        message = message.capitalize()
        return message

    except Exception as e:
        # Debug print for exception
        print("Exception Occurred:", e)
        return "ERROR: Something went wrong :("


translator = WebPortalTranslation()


if __name__ == "__main__":
    translator
    print(translation_file)
