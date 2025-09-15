import schemas
import utils
from CONSTANTS import CollInfo, DBInfo

from .mongo_connect import mongodb_client


def create_integration_requests_database(
    integration_data: schemas.CreateIntegrationRequest,
):
    """
    Create integration requests database.

    Args:
        integration_data (schemas.CreateIntegrationRequest): The integration data to be inserted.

    Returns:
        The result of inserting the integration data into the guest_users collection.
    """
    try:
        return mongodb_client[DBInfo.database][
            CollInfo.integration_requests
        ].insert_one(integration_data.dict())

    except Exception as e:
        utils.raise_non_http_exception(e=e)
