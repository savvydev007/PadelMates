import os
from decimal import Decimal
from typing import Any, DefaultDict, Dict, List, Optional, Tuple

import pymongo
from bson import ObjectId
from dotenv import load_dotenv
from pymongo import MongoClient, UpdateMany, UpdateOne

load_dotenv()

database_url: str = str(os.getenv("MONGODB_DATABASE_URL"))
database_url = database_url.replace("<username>", os.getenv("MONGODB_USERNAME"))  # type: ignore
database_url = database_url.replace("<password>", os.getenv("MONGODB_PASSWORD"))  # type: ignore
client: MongoClient = pymongo.MongoClient(host=database_url)

database_name = "padelmates_dryrun"  # padelmates_v2
# club_clubs = "club_clubs"
db = client[database_name]


table_name = db["club_prices"]

# print("db_name",db)
# print("-----",table_name)
collection_names = db.list_collection_names()
# print("Collection names:", collection_names)
latest_objects = db["club_prices"].find({"club_id": "gekABhDLi9YwbIG1Z28CVe3o9GA2"})


interval_prices = [
    {"duration": 60, "price": 0},
    {"duration": 90, "price": 0},
    {"duration": 120, "price": 0},  # Placeholder price for duration 120
    {"duration": 150, "price": 0},  # Placeholder price for duration 120
]

# Define the update operation
update_operation = {"$set": {"interval_prices": interval_prices}}

update_result_list = []
for i in latest_objects:
    # if "interval_prices" not in i:
    # Update the latest object in the database
    price = i.get("price")
    print(f"Price from document {i}: {price}")
    # Update the interval_prices field with the extracted price for duration 60
    update_operation["$set"]["interval_prices"][0]["price"] = price
    update_operation["$set"]["interval_prices"][1]["price"] = price * 1.5
    update_operation["$set"]["interval_prices"][2]["price"] = price * 2
    update_operation["$set"]["interval_prices"][3]["price"] = price * 2.5
    update_result = db["club_prices"].update_one({"_id": i["_id"]}, update_operation)
    if update_result:
        update_result_list.append(update_result)
        print("updated_result_lst", update_result_list)
    print("update_result42", update_result)

    print("---", update_result)
    if update_result.modified_count == 1:
        print("Interval prices added successfully to the latest object.")
    else:
        print("Failed to add interval prices to the latest object.")

print("last line 54")
