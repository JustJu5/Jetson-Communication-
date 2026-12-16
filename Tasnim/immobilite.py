
import csv
import json
import math
from datetime import datetime

# Parametres experimentaux
seuil_distance = 15
seuil_duree = 10

operateurs = {}
alertes = []

with open("historique_tracking.csv", "r") as f:

    reader = csv.DictReader(f)

    for ligne in reader:

        if not ligne["id"].strip():
            continue

        identifiant = int(ligne["id"])
        image = int(ligne["image"])
        heure = ligne["heure"]

        temps = datetime.strptime(
            heure, "%H:%M:%S"
        )

        x = float(ligne["position_x"])
        y = float(ligne["position_y"])

        if identifiant not in operateurs:

            operateurs[identifiant] = {
                "reference_x": x,
                "reference_y": y,
                "debut": temps,
                "dernier_temps": temps,
                "derniere_image": image,
                "duree": 0.0,
                "duree_max": 0.0,
                "etat": "indetermine",
                "alerte_envoyee": False
            }

            continue

        infos = operateurs[identifiant]

        distance = math.hypot(
            x - infos["reference_x"],
            y - infos["reference_y"]
        )

        intervalle = (
            temps - infos["dernier_temps"]
        ).total_seconds()

        continuite = (
            0 <= intervalle <= 1
            and image ==
            infos["derniere_image"] + 1
        )

        if continuite and distance <= seuil_distance:

            infos["duree"] = (
                temps - infos["debut"]
            ).total_seconds()

            infos["etat"] = "immobile"

        else:

            infos["reference_x"] = x
            infos["reference_y"] = y
            infos["debut"] = temps
            infos["duree"] = 0.0
            infos["alerte_envoyee"] = False

            if continuite:
                infos["etat"] = "en_mouvement"
            else:
                infos["etat"] = "indetermine"

        infos["duree_max"] = max(
            infos["duree_max"],
            infos["duree"]
        )

        if infos["duree"] >= seuil_duree:

            infos["etat"] = "immobilite_prolongee"

            if not infos["alerte_envoyee"]:

                alertes.append({
                    "id": identifiant,
                    "image": image,
                    "heure": heure,
                    "duree_immobilite_s": infos["duree"],
                    "alerte": "IMMOBILITE_PROLONGEE"
                })

                infos["alerte_envoyee"] = True

        infos["dernier_temps"] = temps
        infos["derniere_image"] = image


resultats = []

for identifiant, infos in operateurs.items():

    resultats.append({
        "id": identifiant,
        "dernier_etat_observe": infos["etat"],
        "derniere_heure":
            infos["dernier_temps"].strftime("%H:%M:%S"),
        "duree_immobilite_s": infos["duree"],
        "duree_max_immobilite_s": infos["duree_max"]
    })

    print("\nOperateur ID :", identifiant)
    print("Etat :", infos["etat"])
    print("Duree immobilite :", infos["duree"], "s")
    print("Duree maximale :", infos["duree_max"], "s")


with open("resultats_immobilite.json", "w") as f:

    json.dump({
        "mode": "experimental",
        "seuil_distance_px": seuil_distance,
        "seuil_duree_s": seuil_duree,
        "nombre_alertes": len(alertes),
        "operateurs": resultats,
        "alertes": alertes
    }, f, indent=4)

print("\nAnalyse terminee")
print("Nombre alertes :", len(alertes))
print("Resultats : resultats_immobilite.json")

