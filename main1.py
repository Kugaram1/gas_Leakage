#!/usr/bin/env python3
import paho.mqtt.client as mqtt
import json
import os
from datetime import datetime
from pymongo import MongoClient
from bson import ObjectId

# ---------------- MongoDB Settings ----------------
MONGODB_URI = "mongodb+srv://e22330_db_user:gasleak123@cluster0.kekeg0h.mongodb.net/myDatabase?retryWrites=true&w=majority&appName=Cluster0"
DB_NAME = "sensor_db"
COLLECTION_NAME = "sensor_readings"

# ---------------- MongoDB Client ----------------
try:
    client_mongo = MongoClient(MONGODB_URI)
    db = client_mongo[DB_NAME]
    collection = db[COLLECTION_NAME]
    print("✅ Connected to MongoDB successfully!")
except Exception as e:
    print(f"❌ MongoDB connection failed: {e}")
    client_mongo = None

# ---------------- File Settings ----------------
JSON_FILENAME = "sensor_data.json"
MAX_ENTRIES = 1000

# ---------------- JSON Helpers ----------------
def load_existing_data():
    if os.path.exists(JSON_FILENAME):
        try:
            with open(JSON_FILENAME, "r") as f:
                return json.load(f)
        except Exception:
            return {"sensor_data": []}
    return {"sensor_data": []}

def save_to_json(topic, payload):
    existing_data = load_existing_data()
    data_with_timestamp = {
        "timestamp": datetime.now().isoformat(),
        "topic": topic,
        "payload": payload
    }
    existing_data["sensor_data"].append(data_with_timestamp)
    if len(existing_data["sensor_data"]) > MAX_ENTRIES:
        existing_data["sensor_data"] = existing_data["sensor_data"][-MAX_ENTRIES:]
    with open(JSON_FILENAME, "w") as f:
        json.dumps(existing_data, f, indent=2)
    print(f"💾 Data saved to {JSON_FILENAME}")

# ---------------- MongoDB Functions ----------------
def save_to_mongodb(topic, payload):
    if client_mongo is None:
        print("❌ MongoDB client not available")
        return
    
    try:
        # Parse the JSON payload
        sensor_data = json.loads(payload)
        
        # Add metadata
        document = {
            "topic": topic,
            "slave_id": sensor_data.get("id", "unknown"),
            "sensor_name": sensor_data.get("name", "unknown"),
            "raw_value": sensor_data.get("last_values", {}).get("raw", 0),
            "voltage": sensor_data.get("last_values", {}).get("voltage", 0.0),
            "percentage": sensor_data.get("last_values", {}).get("percentage", 0.0),
            "location": sensor_data.get("location", "unknown"),
            "active": sensor_data.get("active", False),
            "timestamp": datetime.now(),
            "original_timestamp": sensor_data.get("timestamp"),
            "full_data": sensor_data
        }
        
        # Insert into MongoDB
        result = collection.insert_one(document)
        print(f"✅ Saved to MongoDB - ID: {result.inserted_id}")
        
        return result.inserted_id
        
    except json.JSONDecodeError:
        print(f"❌ Invalid JSON: {payload}")
    except Exception as e:
        print(f"❌ MongoDB save error: {e}")

# ---------------- MQTT Callbacks ----------------
def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("✅ Connected to MQTT broker!")
        # Subscribe to all sensor raw data and alerts
        client.subscribe("sensor/raw/#")
        client.subscribe("sensor/alert/#")
        client.subscribe("device/#")
        print("📡 Subscribed to sensor topics")
        print("\n📊 Waiting for ESP32 data...\n")
    else:
        print(f"❌ MQTT connection failed with code {rc}")

def on_message(client, userdata, msg):
    timestamp = datetime.now().strftime("%H:%M:%S")
    payload = msg.payload.decode()
    
    print(f"🕒 {timestamp} - 📨 {msg.topic}: {payload}")
    
    # Save to JSON file
    save_to_json(msg.topic, payload)
    
    # Save to MongoDB if it's sensor data
    if msg.topic.startswith("sensor/raw/") or msg.topic.startswith("sensor/alert/"):
        save_to_mongodb(msg.topic, payload)

# ---------------- Database Stats ----------------
def show_db_stats():
    if client_mongo:
        try:
            count = collection.count_documents({})
            print(f"📊 MongoDB has {count} sensor readings")
            
            # Show latest entry
            latest = collection.find_one(sort=[("timestamp", -1)])
            if latest:
                print(f"⏰ Latest: {latest['slave_id']} - {latest['timestamp']}")
        except Exception as e:
            print(f"❌ Error getting stats: {e}")

# ---------------- Main ----------------
def main():
    # Create MQTT client
    client_mqtt = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client_mqtt.on_connect = on_connect
    client_mqtt.on_message = on_message

    # Connect to local broker
    try:
        client_mqtt.connect("localhost", 1883, 60)
        print("🚀 Starting MQTT to MongoDB Bridge")
        print("📍 Press Ctrl+C to stop")
        
        # Show initial stats
        show_db_stats()
        print("-" * 50)
        
        client_mqtt.loop_forever()
        
    except KeyboardInterrupt:
        print("\n🛑 Stopping monitor...")
        client_mqtt.disconnect()
        if client_mongo:
            client_mongo.close()
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()