import paho.mqtt.client as mqtt
import json
from pymongo import MongoClient

# MongoDB setup
client = MongoClient("mongodb://localhost:27017/")
db = client["gas_sensors"]
collection = db["sensor_data"]

def on_message(client, userdata, msg):
    raw_msg = msg.payload.decode("utf-8").strip()
    print(f"📥 Raw message: {raw_msg}")

    if not raw_msg:  # Skip empty payloads
        print("⚠️ Empty message received, skipping...")
        return

    try:
        data = json.loads(raw_msg)

        sensor_id = data.get("id")
        ppm = float(data.get("ppm", -1))  # Default -1 if missing

        print(f"📊 {sensor_id}: {ppm}")

        # Save to MongoDB
        collection.update_one(
            {"id": sensor_id},
            {"$set": {
                "name": data.get("name"),
                "active": data.get("active"),
                "ppm": ppm,
                "location": data.get("location"),
                "timestamp": data.get("timestamp")
            }},
            upsert=True
        )
        print(f"✅ MongoDB updated: {sensor_id} ppm={ppm}")

    except json.JSONDecodeError as e:
        print(f"❌ JSON decode error: {e} | Message: {raw_msg}")
    except Exception as e:
        print(f"⚠️ MongoDB save error: {e}")

def on_connect(client, userdata, flags, rc):
    print("Connected with result code "+str(rc))
    client.subscribe("sensor/raw/#")  # adjust topic

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect("localhost", 1883, 60)
client.loop_forever()