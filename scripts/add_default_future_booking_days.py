import os

import pymongo
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

database_url: str = str(os.getenv("MONGODB_DATABASE_URL"))
database_url = database_url.replace("<username>", os.getenv("MONGODB_USERNAME"))  # type: ignore
database_url = database_url.replace("<password>", os.getenv("MONGODB_PASSWORD"))  # type: ignore
client: MongoClient = pymongo.MongoClient(host=database_url)

database_name = "padelmates_dryrun"  # padelmates_v2
club_clubs = "club_clubs"
db = client[database_name]
club_collection = db[club_clubs]

# Update all documents in the collection
club_collection.update_many({}, {"$set": {"default_future_booking_days": 14}})

print("Default future booking days set to 14 for all documents.")
