from pymongo import MongoClient
from pymongo.server_api import ServerApi

from configs import config_loader

# Replaces <username> and <password> with the actual username and password
database_url: str = config_loader.mongo_db_config["database_url"]
database_url = database_url.replace(
    "<username>", config_loader.mongo_db_config["username"]
)
database_url = database_url.replace(
    "<password>", config_loader.mongo_db_config["password"]
)

mongodb_client: MongoClient = MongoClient(host=database_url, server_api=ServerApi("1"))
