from ultralytics import YOLO
import cv2
import time
import csv
import os
import json
import paho.mqtt.client as mqtt


# MQTT


mqtt_client = mqtt.Client()
mqtt_client.connect("10.169.196.212", 1883, 60)
mqtt_client.loop_start()

# YOLO POSE


model = YOLO("yolov8n-pose.pt")

NOMS = [
    "nez",
    "oeil_g",
    "oeil_d",
    "oreille_g",
    "oreille_d",
    "epaule_g",
    "epaule_d",
    "coude_g",
    "coude_d",
    "poignet_g",
    "poignet_d",
    "hanche_g",
    "hanche_d",
    "genou_g",
    "genou_d",
    "cheville_g",
    "cheville_d"
]


# WEBCAM


cap = cv2.VideoCapture(0)

frame_count = 0
last_count = -1

print("Surveillance YOLO Pose démarrée...")
print("-" * 50)


# CSV


csv_file = "historique.csv"

if not os.path.exists(csv_file):
    with open(csv_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["heure", "personnes", "fps"])


# BOUCLE PRINCIPALE


while True:

    ret, frame = cap.read()

    if not ret:
        print("Erreur lecture webcam")
        break

    t0 = time.time()

    # Détection YOLO Pose
    results = model(
        frame,
        classes=[0],
        verbose=False
    )

    result = results[0]

    nb_personnes = len(result.boxes)

    fps = 1 / max(time.time() - t0, 1e-6)

    frame_count += 1

    current_time = time.strftime("%H:%M:%S")

    if nb_personnes != last_count:
        print(
            f"[{current_time}] "
            f"Personnes détectées : {nb_personnes} "
            f"| FPS : {fps:.2f}"
        )

    # SAUVEGARDE CSV


    with open(csv_file, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            current_time,
            nb_personnes,
            round(fps, 2)
        ])


    # BOUNDING BOXES + POSE

    detections = []

    keypoints = result.keypoints

    for i, box in enumerate(result.boxes):

        x1, y1, x2, y2 = box.xyxy[0].tolist()

        largeur = x2 - x1
        hauteur = y2 - y1

        ratio = hauteur / max(largeur, 1e-6)

        if ratio > 1.4:
            position = "debout"
        elif ratio > 0.8:
            position = "assis"
        else:
            position = "debout"

        # Récupération des 17 articulations
        articulations = {}

        if keypoints is not None:

            points = keypoints.xy[i].cpu().numpy()

            confiances = (
                keypoints.conf[i].cpu().numpy()
                if keypoints.conf is not None
                else None
            )

            for j, point in enumerate(points):

                x = float(point[0])
                y = float(point[1])

                confiance = (
                    float(confiances[j])
                    if confiances is not None
                    else 1.0
                )

                if confiance >= 0.5:
                    articulations[NOMS[j]] = {
                        "x": round(x, 2),
                        "y": round(y, 2),
                        "conf": round(confiance, 2)
                    }
                else:
                    articulations[NOMS[j]] = None

        detections.append({
            "x1": int(x1),
            "y1": int(y1),
            "x2": int(x2),
            "y2": int(y2),
            "conf": round(float(box.conf[0]), 2),
            "position": position,
            "articulations": articulations
        })


    # MESSAGE MQTT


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

    # SAUVEGARDE IMAGE


    if frame_count % 50 == 0:

        annotated = result.plot()

        filename = f"detection_{frame_count}.jpg"

        cv2.imwrite(filename, annotated)

        print(f"Image sauvegardée : {filename}")


# FIN


cap.release()

mqtt_client.loop_stop()
mqtt_client.disconnect()
