#!/usr/bin/env python3
import paho.mqtt.client as mqtt
import json
import os
from datetime import datetime

# ---------------- File Settings ----------------
JSON_FILENAME = "sensor_data.json"
MAX_ENTRIES = 1000  # Keep only last 1000 records


# ---------------- JSON Helpers ----------------
def load_existing_data():
    """Load existing data from JSON file"""
    if os.path.exists(JSON_FILENAME):
        try:
            with open(JSON_FILENAME, "r") as f:
                return json.load(f)
        except Exception:
            return {"sensor_data": []}
    return {"sensor_data": []}


def save_to_json(topic, payload):
    """Save MQTT data with timestamp into JSON"""
    existing_data = load_existing_data()

    data_with_timestamp = {
        "timestamp": datetime.now().isoformat(),
        "topic": topic,
        "payload": payload
    }

    existing_data["sensor_data"].append(data_with_timestamp)

    # Trim old data
    if len(existing_data["sensor_data"]) > MAX_ENTRIES:
        existing_data["sensor_data"] = existing_data["sensor_data"][-MAX_ENTRIES:]
    with open(JSON_FILENAME, "w") as f:
        json.dump(existing_data, f, indent=2)

    print(f"💾 Data saved to {JSON_FILENAME}")


# ---------------- MQTT Callbacks ----------------
def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("✅ Connected to MQTT broker!")
        client.subscribe("sensor/#")
        print("📡 Subscribed to all sensor topics")
        print("\n📊 Waiting for ESP32 data...\n")
    else:
        print(f"❌ Connection failed with code {rc}")


def on_message(client, userdata, msg):
    timestamp = datetime.now().strftime("%H:%M:%S")
    payload = msg.payload.decode()

    print(f"🕒 {timestamp} - 📨 {msg.topic}: {payload}")
    save_to_json(msg.topic, payload)


# ---------------- Main ----------------
def main():
    # Create MQTT client (API v2 since it works for you)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    # Connect to local broker
    client.connect("localhost", 1883, 60)

    print("🚀 Starting MQTT Terminal Monitor (Press Ctrl+C to stop)")
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n🛑 Stopping monitor...")
        client.disconnect()


if __name__ == "__main__":
    main()