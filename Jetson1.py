  GNU nano 4.8                                                                                     surveillance.py
from ultralytics import YOLO
import cv2
import time
import csv
import os
import json
import paho.mqtt.client as mqtt

# ------------------------
# MQTT
# ------------------------

mqtt_client = mqtt.Client()
mqtt_client.connect("10.169.196.212", 1883, 60)
mqtt_client.loop_start()

# ------------------------
# YOLO
# ------------------------

model = YOLO("yolov8n.pt")

# ------------------------
# Webcam
# ------------------------

cap = cv2.VideoCapture(0)

frame_count = 0
last_count = -1

print("Surveillance démarrée...")
print("-" * 50)

# ------------------------
# CSV
# ------------------------

csv_file = "historique.csv"

if not os.path.exists(csv_file):
    with open(csv_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["heure", "personnes", "fps"])

# ------------------------
# Boucle principale
while True:

    ret, frame = cap.read()

    if not ret:
        print("Erreur lecture webcam")
        break

    t0 = time.time()

    results = model(
        frame,
        classes=[0],
        verbose=False
    )

    nb_personnes = len(results[0].boxes)

    fps = 1 / (time.time() - t0)

    frame_count += 1

    current_time = time.strftime("%H:%M:%S")

    if nb_personnes != last_count:

        print(
            f"[{current_time}] "
            f"Personnes détectées : {nb_personnes} "
            f"| FPS : {fps:.2f}"
        )

        # Sauvegarde CSV

        with open(csv_file, "a", newline="") as f:
            writer = csv.writer(f)

            writer.writerow([
                current_time,
                nb_personnes,
                round(fps, 2)
            ])

        # Bounding boxes YOLO

        detections = []
        
        for box in results[0].boxes:

            x1, y1, x2, y2 = box.xyxy[0].tolist()

            detections.append(
                {
                    "x1": int(x1),
                    "y1": int(y1),
                    "x2": int(x2),
                    "y2": int(y2),
                    "conf": round(
                        float(box.conf[0]),
                        2
                    )
                }
            )

        # Message MQTT

        message = {
            "heure": current_time,
            "personnes": nb_personnes,
            "fps": round(fps, 2),
            "detections": detections
        }

        mqtt_client.publish(
            "surveillance/personnes",
            json.dumps(message)
        )

        last_count = nb_personnes

    # Sauvegarde image

    if frame_count % 60 == 0:

        annotated = results[0].plot()

        filename = (
            f"detection_{frame_count}.jpg"
        )

        cv2.imwrite(
            filename,    f"detection_{frame_count}.jpg"
        )

        cv2.imwrite(
            filename,
            annotated
        )

        print(
            f"Image sauvegardée : {filename}"
        )

# ------------------------
# Fin
# ------------------------

cap.release()

mqtt_client.loop_stop()
mqtt_client.disconnect()

