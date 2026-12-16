
import csv
import json
import cv2
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from datetime import datetime

operateurs = {}
nombre_predictions = 5

# 1. Lecture des donnees
with open("historique_tracking.csv", "r") as f:

    reader = csv.DictReader(f)

    for ligne in reader:

        if not ligne["id"].strip():
            continue

        identifiant = int(ligne["id"])

        point = {
            "image": int(ligne["image"]),
            "heure": ligne["heure"],
            "x": float(ligne["position_x"]),
            "y": float(ligne["position_y"])
        }

        operateurs.setdefault(
            identifiant, []
        ).append(point)


resultats = []

plt.figure(figsize=(10, 7))

# 2. Prediction par operateur
for identifiant, points in operateurs.items():

    points.sort(key=lambda p: p["image"])

    # Conserver le dernier segment continu
    segment = []

    for point in points:

        if segment:

            precedent = segment[-1]

            t1 = datetime.strptime(
                precedent["heure"], "%H:%M:%S"
            )

            t2 = datetime.strptime(
                point["heure"], "%H:%M:%S"
            )

            dt = (t2 - t1).total_seconds()

            if (
                point["image"] !=
                precedent["image"] + 1
                or dt < 0
                or dt > 1
            ):
                segment = []

        segment.append(point)

    # Verifier les donnees disponibles
    if len(segment) < 3:

        resultats.append({
            "id": identifiant,
            "etat": "donnees_insuffisantes",
            "predictions": []
        })

        print("\nID :", identifiant)
        print("Donnees insuffisantes")

        continue

    # 3. Initialisation du filtre de Kalman
    # Etat : x, y, vx, vy
    kalman = cv2.KalmanFilter(4, 2)

    kalman.transitionMatrix = np.array([
        [1, 0, 1, 0],
        [0, 1, 0, 1],
        [0, 0, 1, 0],
        [0, 0, 0, 1]
    ], dtype=np.float32)

    kalman.measurementMatrix = np.array([
        [1, 0, 0, 0],
        [0, 1, 0, 0]
    ], dtype=np.float32)

    kalman.processNoiseCov = (
        np.eye(4, dtype=np.float32) * 0.1
    )

    kalman.measurementNoiseCov = (
        np.eye(2, dtype=np.float32) * 10
    )

    kalman.errorCovPost = (
        np.eye(4, dtype=np.float32) * 100
    )

    kalman.statePost = np.array([
        [segment[0]["x"]],
        [segment[0]["y"]],
        [0],
        [0]
    ], dtype=np.float32)

    # 4. Mise a jour avec les observations
    for point in segment[1:]:

        kalman.predict()

        mesure = np.array([
            [point["x"]],
            [point["y"]]
        ], dtype=np.float32)

        kalman.correct(mesure)

    # 5. Prediction des prochaines positions
    predictions = []

    print("\nOperateur ID :", identifiant)

    for i in range(nombre_predictions):

        prediction = kalman.predict()

        x = round(float(prediction[0, 0]), 2)
        y = round(float(prediction[1, 0]), 2)

        predictions.append({
            "etape_future": i + 1,
            "position_x": x,
            "position_y": y,
            "hors_image": not (
                0 <= x <= 640
                and 0 <= y <= 480
            )
        })

        print("Prediction", i + 1, ":", x, y)

    resultats.append({
        "id": identifiant,
        "etat": "prediction_disponible",
        "nombre_observations": len(segment),
        "derniere_position": segment[-1],
        "predictions": predictions
    })

    # 6. Representation graphique
    x_reel = [p["x"] for p in segment]
    y_reel = [p["y"] for p in segment]

    x_pred = [x_reel[-1]] + [
        p["position_x"] for p in predictions
    ]

    y_pred = [y_reel[-1]] + [
        p["position_y"] for p in predictions
    ]

    courbe = plt.plot(
        x_reel, y_reel,
        "o-",
        label=f"ID {identifiant} observe"
    )

    plt.plot(
        x_pred, y_pred,
        "x--",
        color=courbe[0].get_color(),
        label=f"ID {identifiant} prediction"
    )


# Configuration du graphique
plt.title("Prediction des deplacements - Kalman")
plt.xlabel("Position X (pixels)")
plt.ylabel("Position Y (pixels)")
plt.gca().invert_yaxis()
plt.grid(True)

if plt.gca().has_data():
    plt.legend()

plt.tight_layout()
plt.savefig("prediction.png", dpi=150)
plt.close()

# 7. Export JSON
with open("resultats_prediction.json", "w") as f:

    json.dump({
        "mode": "experimental",
        "algorithme": "Filtre de Kalman",
        "unite_position": "pixels",
        "unite_horizon": "etapes_observation",
        "nombre_predictions": nombre_predictions,
        "operateurs": resultats
    }, f, indent=4)

print("\nAnalyse terminee")
print("JSON : resultats_prediction.json")
print("Graphique : prediction.png")

