import json
import csv
import os
import paho.mqtt.client as mqtt

csv_file = "historique_recu.csv"

if not os.path.exists(csv_file):
    with open(csv_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "heure",
            "personnes",
            "fps",
            "x1",
            "x2",
            "y1",
            "y2",
            "conf",
            "position"
        ])

def on_message(client, userdata, msg):

    data = json.loads(msg.payload.decode())

    print(data)
    detections = data.get("detections", [])

    with open(csv_file, "a", newline="") as f:
        writer = csv.writer(f)

    for det in detections:

        with open(csv_file, "a", newline="") as f:

            writer = csv.writer(f)

            writer.writerow([
                data.get("heure"),
                data.get("personnes"),
                data.get("fps"),
                det.get("x1"),
                det.get("y1"),
                det.get("x2"),
                det.get("y2"),
                det.get("conf"),
                det.get("position")
            ])

client = mqtt.Client()

client.on_message = on_message

client.connect("localhost", 1883)

client.subscribe("surveillance/personnes")

print("En attente...")

client.loop_forever()
