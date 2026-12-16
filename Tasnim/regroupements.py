
import csv
import json
import numpy as np
from sklearn.cluster import DBSCAN
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

# Parametres experimentaux
distance_max = 100
minimum_personnes = 2

images = []
positions = []
cle_precedente = None

# 1. Lecture des donnees brutes
with open("historique_recu.csv", "r") as f:

    reader = csv.reader(f)

    for ligne in reader:

        if len(ligne) != 9:
            positions = []
            cle_precedente = None
            continue

        try:
            heure = ligne[0]
            personnes = int(ligne[1])
            fps = float(ligne[2])

            x1 = float(ligne[3])
            y1 = float(ligne[4])
            x2 = float(ligne[5])
            y2 = float(ligne[6])

        except ValueError:
            positions = []
            cle_precedente = None
            continue

        if personnes <= 0:
            positions = []
            cle_precedente = None
            continue

        x = (x1 + x2) / 2
        y = y2

        cle = (heure, personnes, fps)

        if cle != cle_precedente:
            positions = []
            cle_precedente = cle

        positions.append([x, y])

        if len(positions) == personnes:

            images.append({
                "image": len(images) + 1,
                "heure": heure,
                "personnes": personnes,
                "positions": positions.copy()
            })

            positions = []
            cle_precedente = None


# 2. Detection des regroupements
resultats = []
images_avec_regroupement = 0
total_regroupements = 0
derniere_image_groupe = None

for image in images:

    points = np.array(image["positions"])

    modele = DBSCAN(
        eps=distance_max,
        min_samples=minimum_personnes
    )

    labels = modele.fit_predict(points)

    groupes = []

    for label in sorted(set(labels)):

        # -1 correspond aux points isoles
        if label == -1:
            continue

        membres = points[labels == label]

        groupes.append({
            "groupe": int(label) + 1,
            "nombre_personnes": len(membres),
            "positions": membres.tolist()
        })

    nombre_groupes = len(groupes)

    if nombre_groupes > 0:

        images_avec_regroupement += 1
        total_regroupements += nombre_groupes

        print("\nImage :", image["image"])
        print("Heure :", image["heure"])
        print("Regroupements :", nombre_groupes)

        for groupe in groupes:

            print("Groupe :", groupe["groupe"])
            print("Nombre personnes :",
                  groupe["nombre_personnes"])

        derniere_image_groupe = (
            image, points, labels
        )

    resultats.append({
        "image": image["image"],
        "heure": image["heure"],
        "personnes_detectees":
            image["personnes"],
        "nombre_regroupements": nombre_groupes,
        "regroupement_detecte": nombre_groupes > 0,
        "groupes": groupes,
        "personnes_isolees":
            int(np.sum(labels == -1))
    })


# 3. Representation graphique
plt.figure(figsize=(10, 7))

if derniere_image_groupe is not None:

    image, points, labels = derniere_image_groupe

    for label in sorted(set(labels)):

        membres = points[labels == label]

        nom = (
            "Personnes isolees"
            if label == -1
            else f"Groupe {label + 1}"
        )

        plt.scatter(
            membres[:, 0],
            membres[:, 1],
            s=100,
            label=nom
        )

    plt.title(
        f"Regroupements - Image {image['image']}"
    )

    plt.legend()

else:

    plt.title("Aucun regroupement detecte")

plt.xlabel("Position X (pixels)")
plt.ylabel("Position Y (pixels)")
plt.xlim(0, 640)
plt.ylim(480, 0)
plt.gca().set_aspect("equal")
plt.grid(True)
plt.tight_layout()

plt.savefig("regroupements.png", dpi=150)
plt.close()


# 4. Export JSON pour Jetson 3
with open("resultats_regroupements.json", "w") as f:

    json.dump({
        "mode": "experimental",
        "algorithme": "DBSCAN",
        "distance_max_px": distance_max,
        "minimum_personnes": minimum_personnes,
        "images_analysees": len(images),
        "images_avec_regroupement":
            images_avec_regroupement,
        "total_groupes_observes":
            total_regroupements,
        "resultats": resultats
    }, f, indent=4)

print("\nAnalyse terminee")
print("Images analysees :", len(images))
print("Images avec regroupement :",
      images_avec_regroupement)
print("Total groupes observes :",
      total_regroupements)
print("JSON : resultats_regroupements.json")
print("Graphique : regroupements.png")

