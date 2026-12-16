
import csv
import json
import math
from datetime import datetime

operateurs = {}

# Lecture des positions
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

# Calcul des vitesses par ID
for identifiant, points in operateurs.items():

    points.sort(key=lambda p: p["image"])

    vitesses = []
    distance_totale = 0.0
    temps_total = 0.0
    intervalles_ignores = 0

    for i in range(1, len(points)):

        precedent = points[i - 1]
        actuel = points[i]

        t1 = datetime.strptime(
            precedent["heure"], "%H:%M:%S"
        )

        t2 = datetime.strptime(
            actuel["heure"], "%H:%M:%S"
        )

        dt = (t2 - t1).total_seconds()

        # Ignorer les interruptions et
        # les intervalles non mesurables
        if (
            dt <= 0
            or dt > 1
            or actuel["image"] !=
            precedent["image"] + 1
        ):
            intervalles_ignores += 1
            continue

        distance = math.hypot(
            actuel["x"] - precedent["x"],
            actuel["y"] - precedent["y"]
        )

        vitesse = distance / dt

        distance_totale += distance
        temps_total += dt

        vitesses.append({
            "image": actuel["image"],
            "heure": actuel["heure"],
            "vitesse_px_s": round(vitesse, 2)
        })

    if vitesses:

        vitesse_moyenne = round(
            distance_totale / temps_total, 2
        )

        vitesse_maximale = max(
            v["vitesse_px_s"] for v in vitesses
        )

        etat = "estimation_disponible"

    else:

        vitesse_moyenne = None
        vitesse_maximale = None
        etat = "donnees_insuffisantes"

    resultats.append({
        "id": identifiant,
        "etat": etat,
        "vitesse_moyenne_px_s": vitesse_moyenne,
        "vitesse_maximale_px_s": vitesse_maximale,
        "nombre_mesures": len(vitesses),
        "intervalles_ignores": intervalles_ignores,
        "vitesses": vitesses
    })

    print("\nOperateur ID :", identifiant)
    print("Etat :", etat)
    print("Vitesse moyenne :", vitesse_moyenne)
    print("Vitesse maximale :", vitesse_maximale)
    print("Nombre mesures :", len(vitesses))
    print("Intervalles ignores :",
          intervalles_ignores)


# Export pour Jetson 3
with open("resultats_vitesse.json", "w") as f:

    json.dump({
        "mode": "experimental",
        "unite": "pixels/seconde",
        "operateurs": resultats
    }, f, indent=4)

print("\nAnalyse terminee")
print("Resultats : resultats_vitesse.json")

