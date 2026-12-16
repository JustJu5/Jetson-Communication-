import json
import csv
import os
import paho.mqtt.client as mqtt

csv_file = "historique_recu.csv"

# Vider le fichier CSV à chaque lancement
with open(csv_file, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "heure", "personnes", "fps",
        "x1", "y1", "x2", "y2",
        "conf", "position"
    ])
    
def on_message(client, userdata, msg):

    data = json.loads(msg.payload.decode())

    print(data)

    with open(csv_file, "a", newline="") as f:
        writer = csv.writer(f)

        writer.writerow([
            data["heure"],
            data["personnes"],
            data["fps"]
        ])

client = mqtt.Client()

client.on_message = on_message

client.connect("localhost", 1883)

client.subscribe("surveillance/personnes")

print("En attente...")

client.loop_forever()
