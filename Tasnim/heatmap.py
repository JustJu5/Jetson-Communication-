
import csv
import json
import cv2
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

# Dimensions de l'image
largeur = 640
hauteur = 480

# Matrice de frequentation
heatmap = np.zeros(
    (hauteur, largeur),
    dtype=np.float32
)

nombre_positions = 0

# Statistiques par zone
zones = {
    "gauche": 0,
    "centre": 0,
    "droite": 0
}

# 1. Lecture des donnees brutes
with open("historique_recu.csv", "r") as f:

    reader = csv.reader(f)

    for ligne in reader:

        if len(ligne) != 9:
            continue

        try:

            x1 = float(ligne[3])
            y1 = float(ligne[4])
            x2 = float(ligne[5])
            y2 = float(ligne[6])

        except ValueError:
            continue

        if not (
            0 <= x1 < x2 <= largeur
            and 0 <= y1 < y2 <= hauteur
        ):
            continue

        # Position de la personne
        x = (x1 + x2) / 2
        y = y2

        # Limiter aux dimensions de la matrice
        x = min(int(x), largeur - 1)
        y = min(int(y), hauteur - 1)

        # Accumulation des detections
        heatmap[y, x] += 1

        nombre_positions += 1

        # Repartition par zone
        if x < largeur / 3:

            zones["gauche"] += 1

        elif x < 2 * largeur / 3:

            zones["centre"] += 1

        else:

            zones["droite"] += 1


# 2. Lissage de la carte thermique
heatmap_lissee = cv2.GaussianBlur(
    heatmap, (0, 0), sigmaX=20,
    borderType=cv2.BORDER_REPLICATE
)

# Normalisation
maximum = float(heatmap_lissee.max())

if maximum > 0:

    heatmap_lissee /= maximum


# 3. Generation du graphique
plt.figure(figsize=(10, 7))

plt.imshow(
    heatmap_lissee,
    cmap="jet",
    origin="upper",
    vmin=0,
    vmax=1
)

plt.colorbar(
    label="Densite relative des detections"
)

plt.title("Heatmap de frequentation")
plt.xlabel("Position X (pixels)")
plt.ylabel("Position Y (pixels)")

plt.tight_layout()
plt.savefig("heatmap.png", dpi=150)
plt.close()


# 4. Calcul des pourcentages
statistiques = []

for nom, nombre in zones.items():

    pourcentage = (
        round(nombre / nombre_positions * 100, 2)
        if nombre_positions > 0 else None
    )

    statistiques.append({
        "zone": nom,
        "nombre_detections": nombre,
        "pourcentage": pourcentage
    })

    print("\nZone :", nom)
    print("Nombre detections :", nombre)
    print("Pourcentage :", pourcentage)


zone_max = (
    max(zones, key=zones.get)
    if nombre_positions > 0 else None
)

# 5. Export JSON pour Jetson 3
with open("resultats_heatmap.json", "w") as f:

    json.dump({
        "mode": "experimental",
        "methode": "densite_detections",
        "largeur_image": largeur,
        "hauteur_image": hauteur,
        "nombre_positions_analysees":
            nombre_positions,
        "zone_plus_frequentee": zone_max,
        "zones": statistiques,
        "graphique": "heatmap.png"
    }, f, indent=4)


print("\nAnalyse terminee")
print("Positions analysees :", nombre_positions)
print("Zone plus frequentee :", zone_max)
print("JSON : resultats_heatmap.json")
print("Graphique : heatmap.png")

