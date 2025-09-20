#!/usr/bin/env python3
import json
import paho.mqtt.client as mqtt
from datetime import datetime
from pymongo import MongoClient
import certifi
import os

# ---------------- MongoDB Settings ----------------
MONGODB_URI = "mongodb+srv://e22330_db_user:gasleak123@cluster0.kekeg0h.mongodb.net/myDatabase?retryWrites=true&w=majority&appName=Cluster0"
DB_NAME = "gas_leak"
COLLECTION_NAME = "gas_leak"

try:
    client_mongo = MongoClient(MONGODB_URI, tls=True, tlsCAFile=certifi.where())
    db = client_mongo[DB_NAME]
    collection = db[COLLECTION_NAME]
    print("✅ Connected to MongoDB Atlas")
except Exception as e:
    print("❌ MongoDB connection error:", e)
    client_mongo = None

# ---------------- Local JSON backup ----------------
JSON_FILE = "sensor_data.json"
MAX_ENTRIES = 1000

def save_to_json(data):
    """Append data to local JSON file"""
    try:
        if os.path.exists(JSON_FILE):
            with open(JSON_FILE, "r") as f:
                existing = json.load(f)
        else:
            existing = {"sensor_data": []}
        
        existing["sensor_data"].append(data)
        if len(existing["sensor_data"]) > MAX_ENTRIES:
            existing["sensor_data"] = existing["sensor_data"][-MAX_ENTRIES:]
        
        with open(JSON_FILE, "w") as f:
            json.dump(existing, f, indent=2)
        print(f"💾 Data saved to {JSON_FILE}")
    except Exception as e:
        print(f"❌ JSON save error: {e}")

def save_to_mongodb(data):
    """Update or insert data into MongoDB (1 document per sensor)"""
    if client_mongo is None:
        return
    try:
        document = {
            "slave_id": data.get("id", "unknown"),
            "sensor_name": data.get("name", "unknown"),
            "ppm": float(data.get("ppm", 0)),  # ensure ppm is float
            "location": data.get("location", "unknown"),
            "active": data.get("active", False),
            "timestamp": datetime.now(),
            "original_timestamp": data.get("timestamp"),
            "full_data": data
        }
        collection.update_one(
            {"slave_id": document["slave_id"]},   # find by sensor ID
            {"$set": document},                   # update fields
            upsert=True                           # create if doesn't exist
        )
        print(f"✅ MongoDB updated: {document['slave_id']} ppm={document['ppm']}")
    except Exception as e:
        print(f"❌ MongoDB save error: {e}")

# ---------------- MQTT Callbacks ----------------
TOPIC = "sensor/raw/#"

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("✅ Connected to MQTT broker!")
        client.subscribe(TOPIC)
        print(f"📡 Subscribed to {TOPIC}")
    else:
        print(f"❌ MQTT connection failed with code {rc}")

def on_message(client, userdata, msg):
    try:
        raw = msg.payload.decode()
        print("📥 Raw message:", raw)
        data = json.loads(raw)
        slave_id = data.get("id", "unknown")
        ppm = data.get("ppm", 0)
        print(f"📊 {slave_id}: {ppm}")
        save_to_json(data)
        save_to_mongodb(data)
    except json.JSONDecodeError:
        print(f"❌ Invalid JSON: {msg.payload.decode()}")
    except Exception as e:
        print(f"❌ Error handling message: {e}")

# ---------------- MQTT Client ----------------
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

try:
    client.connect("localhost", 1883, 60)  # Change broker if needed
    print("🚀 Starting MQTT → MongoDB Bridge")
    client.loop_forever()
except KeyboardInterrupt:
    print("\n🛑 Stopping bridge...")
    client.disconnect()
except Exception as e:
    print(f"❌ MQTT error: {e}")