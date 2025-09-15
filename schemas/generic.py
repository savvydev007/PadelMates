from bson import ObjectId

import utils


class ObjectIdStr(str):
    """
    Custom Pydantic validator for ObjectId strings.

    This class extends the built-in `str` class and is designed to be used as a Pydantic model field for validating ObjectId strings.
    It ensures that the provided value is a valid ObjectId, either as a 12-byte input or a 24-character hex string.
    """

    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, value):
        try:
            ObjectId(str(value))
        except Exception as e:
            utils.raise_exception(
                e=e,
                message=f"{value} is not a valid ObjectId, it must be a 12-byte input or a 24-character hex string",
            )
        return cls(value)
