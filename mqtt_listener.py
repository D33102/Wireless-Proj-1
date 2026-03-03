import json
import paho.mqtt.client as mqtt
from influxdb import InfluxDBClient
from datetime import datetime
import threading

BROKER = "broker.hivemq.com"
TOPIC = "wireless/ymuch/project"

latest_data = {}
data_lock = threading.Lock()

db = InfluxDBClient(host="localhost", port=8086)
db.switch_database("iot")

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT Broker")
        client.subscribe(TOPIC)
    else:
        print("Failed to connect, return code:", rc)


def on_message(client, userdata, msg):
    global latest_data
    try:
        data = json.loads(msg.payload.decode())

        with data_lock:
            latest_data.clear()
            latest_data.update(data)

        print("Decoded JSON:", data)

        json_body = [{
            "measurement": "sensors",
            "time": datetime.utcnow().isoformat(),
            "fields": {
                "temp": float(data["temp"]),
                "humidity": float(data["humidity"]),
                "soil": int(data["soil"]),
                "ec": float(data["ec"]),
                "ldr": int(data["ldr"])
            }
        }]

        db.write_points(json_body)

    except Exception as e:
        print("Error processing message:", e)


def start():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(BROKER, 1883, 60)

    print("🚀 MQTT Listener Started...")
    client.loop_forever()