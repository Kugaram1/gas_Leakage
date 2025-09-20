import json
import paho.mqtt.client as mqtt
import mysql.connector
from datetime import datetime

# ---------- AWS MySQL Settings ----------
db = mysql.connector.connect(
    host="gasleakage1.czsc4cii4zhh.eu-north-1.rds.amazonaws.com",
    user="kugaram",            # change to your username
    password=" voQqos-zodcor-2ragko # change to your password
    database="gas_data"
)
cursor = db.cursor()

# ---------- MQTT Settings ----------
BROKER = "localhost"   # Mosquitto running on your PC
TOPIC = "sensor/raw/#"

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("✅ Connected to MQTT Broker")
        client.subscribe(TOPIC)
    else:
        print("❌ Failed to connect, return code:", rc)

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        slave_id = data.get("id", "unknown")
        name = data.get("name", "unknown")
        ppm = data.get("ppm", 0.0)
        location = data.get("location", "unknown")
        original_ts = data.get("timestamp", 0)

        print(f"📊 {slave_id} | {name} | {ppm} ppm | {location}")

        sql = """INSERT INTO readings (slave_id, sensor_name, ppm, location, ts, original_ts)
                 VALUES (%s, %s, %s, %s, %s, %s)"""
        values = (slave_id, name, ppm, location, datetime.now(), original_ts)
        cursor.execute(sql, values)
        db.commit()
        print("✅ Data saved to AWS MySQL")

    except Exception as e:
        print("❌ Error:", e)

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

print("🚀 Starting MQTT → AWS MySQL bridge")
client.connect(BROKER, 1883, 60)
client.loop_forever()