import json
import paho.mqtt.client as mqtt
from pymongo import MongoClient
import certifi
import datetime
import os

# ---------------- MongoDB Settings ----------------
MONGODB_URI = "mongodb+srv://e22330_db_user:gasleak123@cluster0.kekeg0h.mongodb.net/myDatabase?retryWrites=true&w=majority&appName=Cluster0"
DB_NAME = "sensor_db"
COLLECTION_NAME = "sensor_readings"

try:
    client = MongoClient(MONGODB_URI, tls=True, tlsCAFile=certifi.where())
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]
    print("✅ Connected to MongoDB Atlas")
except Exception as e:
    print("❌ MongoDB connection error:", e)

# ---------------- MQTT Settings ----------------
BROKER = "broker.hivemq.com"
TOPIC = "sensor/raw/#"

# ---------------- File for local backup ----------------
LOG_FILE = "sensor_data.json"

def save_to_json(new_data):
    """Append new data into a JSON file"""
    try:
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, "r") as f:
                data_list = json.load(f)
        else:
            data_list = []

        data_list.append(new_data)

        with open(LOG_FILE, "w") as f:
            json.dump(data_list, f, indent=4)

        print("💾 Data appended to sensor_data.json")
    except Exception as e:
        print(f"❌ JSON save error: {e}")

# ---------------- MQTT Handlers ----------------
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ Connected to MQTT broker!")
        client.subscribe(TOPIC)
        print(f"📡 Subscribed to {TOPIC}")
    else:
        print(f"❌ MQTT connect failed, code {rc}")

def on_message(client, userdata, msg):
    try:
        now = datetime.datetime.now().strftime("%H:%M:%S")
        data = json.loads(msg.payload.decode())

        print(f"\n🕒 {now} - 📨 {msg.topic}: {data}")

        # Save locally
        save_to_json(data)

        # Save to MongoDB
        try:
            collection.insert_one(data)
            print("✅ Data saved to MongoDB Atlas")
        except Exception as e:
            print(f"❌ MongoDB save error: {e}")

    except Exception as e:
        print(f"❌ Message handling error: {e}")

# ---------------- Main ----------------
mqtt_client = mqtt.Client()
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

print("🚀 Starting MQTT → MongoDB Bridge...")
mqtt_client.connect(BROKER, 1883, 60)
mqtt_client.loop_forever()