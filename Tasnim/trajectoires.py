
import csv
import json
import math
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

operateurs = {}

# Lecture des donnees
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

        if identifiant not in operateurs:
            operateurs[identifiant] = []

        operateurs[identifiant].append(point)


resultats = []

plt.figure(figsize=(10, 7))

# Analyse de chaque operateur
for identifiant, points in operateurs.items():

    points.sort(key=lambda p: p["image"])

    distance_totale = 0.0
    interruptions = 0
    segments = [[points[0]]]

    for i in range(1, len(points)):

        precedent = points[i - 1]
        actuel = points[i]

        # Ne pas relier les observations
        # lorsque le suivi est interrompu
        if actuel["image"] != precedent["image"] + 1:

            interruptions += 1
            segments.append([actuel])
            continue

        distance = math.hypot(
            actuel["x"] - precedent["x"],
            actuel["y"] - precedent["y"]
        )

        distance_totale += distance

        segments[-1].append(actuel)

    # Representation graphique
    couleur = None

    for j, segment in enumerate(segments):

        x = [p["x"] for p in segment]
        y = [p["y"] for p in segment]

        courbe = plt.plot(
            x, y,
            marker="o",
            markersize=4,
            color=couleur,
            label=f"ID {identifiant}" if j == 0 else None
        )

        couleur = courbe[0].get_color()

    resultats.append({
        "id": identifiant,
        "nombre_positions": len(points),
        "distance_parcourue_px":
            round(distance_totale, 2),
        "interruptions_suivi": interruptions,
        "position_initiale": points[0],
        "position_finale": points[-1],
        "trajectoire": points,
        "segments": segments
    })

    print("\nOperateur ID :", identifiant)
    print("Nombre positions :", len(points))
    print("Position initiale :", points[0]["x"],
          points[0]["y"])
    print("Position finale :", points[-1]["x"],
          points[-1]["y"])
    print("Distance parcourue :",
          round(distance_totale, 2), "pixels")
    print("Interruptions :", interruptions)


# Configuration du graphique
plt.title("Trajectoires des operateurs")
plt.xlabel("Position X (pixels)")
plt.ylabel("Position Y (pixels)")

plt.xlim(0, 640)
plt.ylim(480, 0)
plt.gca().set_aspect("equal")

plt.grid(True)

if operateurs:
    plt.legend()

plt.tight_layout()

plt.savefig("trajectoires.png", dpi=150)
plt.close()

# Export JSON pour Jetson 3
with open("resultats_trajectoires.json", "w") as f:

    json.dump({
        "mode": "experimental",
        "unite_distance": "pixels",
        "nombre_operateurs_suivis": len(operateurs),
        "operateurs": resultats
    }, f, indent=4)

print("\nAnalyse terminee")
print("JSON : resultats_trajectoires.json")
print("Graphique : trajectoires.png")

