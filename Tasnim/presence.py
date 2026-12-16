
import csv
import json
from datetime import datetime

operateurs = {}

with open("historique_tracking.csv", "r") as f:

    reader = csv.DictReader(f)

    for ligne in reader:

        if not ligne["id"].strip():
            continue

        identifiant = int(ligne["id"])

        heure = datetime.strptime(
            ligne["heure"], "%H:%M:%S"
        )

        if identifiant not in operateurs:

            operateurs[identifiant] = {
                "premiere": heure,
                "derniere": heure,
                "detections": 1
            }

        else:

            operateurs[identifiant]["derniere"] = heure
            operateurs[identifiant]["detections"] += 1

resultats = []

for identifiant, infos in operateurs.items():

    duree = (
        infos["derniere"] - infos["premiere"]
    ).total_seconds()

    resultat = {
        "id": identifiant,
        "premiere_detection":
            infos["premiere"].strftime("%H:%M:%S"),
        "derniere_detection":
            infos["derniere"].strftime("%H:%M:%S"),
        "duree_presence_estimee_s": duree,
        "nombre_detections": infos["detections"]
    }

    resultats.append(resultat)

    print("\nOperateur ID :", identifiant)
    print("Premiere detection :",
          resultat["premiere_detection"])
    print("Derniere detection :",
          resultat["derniere_detection"])
    print("Duree estimee :", duree, "secondes")

with open("resultats_presence.json", "w") as f:

    json.dump(resultats, f, indent=4)

print("\nAnalyse terminee")
print("Resultats : resultats_presence.json")

