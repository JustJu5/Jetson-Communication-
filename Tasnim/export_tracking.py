import csv
import json

images = {}

with open("historique_tracking.csv", "r") as f:

    reader = csv.DictReader(f)

    for ligne in reader:

        image = int(ligne["image"])

        if image not in images:

            images[image] = {
                "image": image,
                "heure": ligne["heure"],
                "personnes_detectees": int(
                    ligne["personnes_detectees"]
                ),
                "personnes_suivies": int(
                    ligne["personnes_suivies"]
                ),
                "operateurs": []
            }

        if ligne["id"]:

            images[image]["operateurs"].append({
                "id": int(ligne["id"]),
                "position_x": float(ligne["position_x"]),
                "position_y": float(ligne["position_y"])
            })

resultats = {
    "images_traitees": len(images),
    "resultats": list(images.values())
}

with open("resultats_tracking.json", "w") as f:

    json.dump(resultats, f, indent=4)

print("Export termine")
print("Images traitees :", len(images))
print("Fichier : resultats_tracking.json")
