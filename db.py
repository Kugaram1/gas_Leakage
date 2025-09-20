# db.py
import os
from pymongo import MongoClient
from datetime import datetime

MONGODB_URI = "mongodb+srv://e22330_db_user:gasleak123@cluster0.kekeg0h.mongodb.net/myDatabase?retryWrites=true&w=majority&appName=Cluster0"
client = MongoClient(MONGODB_URI)

db = client["gas_monitoring"]

readings_col = db["readings"]
slaves_col = db["slaves"]

# Inserts a list of reading dicts (each with ts, slave_id, gas, ppm)
def insert_readings(rows):
    if not rows:
        return
    # PyMongo will store Python datetime objects as BSON datetimes
    readings_col.insert_many(rows)

def fetch_recent_readings(limit=1000):
    cursor = readings_col.find().sort("ts", -1).limit(limit)
    # return list newest->oldest
    return list(cursor)

def clear_all_readings():
    readings_col.delete_many({})

def get_slaves():
    return list(slaves_col.find())

def upsert_slave(slave_dict):
    # use 'id' as unique key
    if "id" not in slave_dict:
        raise ValueError("slave must have 'id' field")
    slaves_col.update_one({"id": slave_dict["id"]}, {"$set": slave_dict}, upsert=True)
