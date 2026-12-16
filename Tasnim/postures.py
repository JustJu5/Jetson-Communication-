
import csv
import json
from datetime import datetime

postures_brutes = {}
operateurs = {}
observations = []

# 1. Lecture des donnees brutes
with open("historique_recu.csv", "r") as f:

    reader = csv.reader(f)

    for ligne in reader:

        if len(ligne) != 9:
            continue

        try:
            cle = (
                ligne[0],
                round(float(ligne[2]), 2),
                float(ligne[3]),
                float(ligne[4]),
                float(ligne[5]),
                float(ligne[6])
            )

            posture = ligne[8].strip().lower()

            if posture == "allongé":
                posture = "allonge"

            if posture not in [
                "assis", "debout", "allonge"
            ]:
                posture = "indetermine"

            postures_brutes.setdefault(
                cle, set()
            ).add(posture)

        except ValueError:
            continue


# 2. Association des postures aux ID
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

        cle = (
            heure,
            round(float(ligne["fps"]), 2),
            float(ligne["x1"]),
            float(ligne["y1"]),
            float(ligne["x2"]),
            float(ligne["y2"])
        )

        candidats = postures_brutes.get(
            cle, set()
        )

        if len(candidats) == 1:
            posture = next(iter(candidats))
        else:
            posture = "indetermine"

        observations.append({
            "image": image,
            "heure": heure,
            "id": identifiant,
            "posture": posture
        })

        if identifiant not in operateurs:

            operateurs[identifiant] = {
                "debout": 0.0,
                "assis": 0.0,
                "allonge": 0.0,
                "indetermine": 0.0,
                "derniere_posture": posture,
                "dernier_temps": temps,
                "derniere_image": image
            }

        else:

            infos = operateurs[identifiant]

            duree = (
                temps - infos["dernier_temps"]
            ).total_seconds()

            # Estimation uniquement entre
            # deux images consecutives
            if (
                0 <= duree <= 1
                and image ==
                infos["derniere_image"] + 1
            ):

                ancienne = infos[
                    "derniere_posture"
                ]

                if ancienne == posture:
                    infos[posture] += duree
                else:
                    infos["indetermine"] += duree

            infos["derniere_posture"] = posture
            infos["dernier_temps"] = temps
            infos["derniere_image"] = image

        print(
            "Image :", image,
            "| ID :", identifiant,
            "| Posture :", posture
        )


# 3. Preparation des resultats
resultats = []

for identifiant, infos in operateurs.items():

    resultat = {
        "id": identifiant,
        "derniere_posture":
            infos["derniere_posture"],
        "temps_debout_s": infos["debout"],
        "temps_assis_s": infos["assis"],
        "temps_allonge_s": infos["allonge"],
        "temps_indetermine_s":
            infos["indetermine"]
    }

    resultats.append(resultat)

    print("\nOperateur ID :", identifiant)
    print("Derniere posture :",
          infos["derniere_posture"])
    print("Temps debout :", infos["debout"], "s")
    print("Temps assis :", infos["assis"], "s")
    print("Temps allonge :", infos["allonge"], "s")
    print("Temps indetermine :",
          infos["indetermine"], "s")


# 4. Export JSON
with open("resultats_postures.json", "w") as f:

    json.dump({
        "mode": "experimental",
        "operateurs": resultats,
        "observations": observations
    }, f, indent=4)

print("\nAnalyse terminee")
print("Resultats : resultats_postures.json")

