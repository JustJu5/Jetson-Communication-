
import csv
import json

# Ligne virtuelle experimentale
ligne_x = 320
marge = 10

# Initialisation des compteurs
entrees = 0
sorties = 0

positions_precedentes = {}
evenements = []

with open("historique_tracking.csv", "r") as f:

    reader = csv.DictReader(f)

    for ligne in reader:

        if not ligne["id"].strip():
            continue

        identifiant = int(ligne["id"])
        heure = ligne["heure"]
        image = int(ligne["image"])
        x = float(ligne["position_x"])
        y = float(ligne["position_y"])

        # Determiner le cote de la ligne
        if x < ligne_x - marge:
            cote = "exterieur"

        elif x > ligne_x + marge:
            cote = "interieur"

        else:
            continue

        # Verifier le deplacement
        if identifiant in positions_precedentes:

            ancien_cote = positions_precedentes[
                identifiant
            ]

            evenement = None

            if ancien_cote == "exterieur" and \
               cote == "interieur":

                entrees += 1
                evenement = "entree"

            elif ancien_cote == "interieur" and \
                 cote == "exterieur":

                sorties += 1
                evenement = "sortie"

            if evenement is not None:

                evenements.append({
                    "id": identifiant,
                    "image": image,
                    "heure": heure,
                    "type": evenement,
                    "position_x": x,
                    "position_y": y
                })

                print("ID :", identifiant)
                print("Heure :", heure)
                print("Evenement :", evenement)
                print("--------------------")

        positions_precedentes[identifiant] = cote

# Resultats destines a Jetson 3
resultats = {
    "mode": "experimental",
    "ligne_virtuelle_x": ligne_x,
    "total_entrees": entrees,
    "total_sorties": sorties,
    "evenements": evenements
}

with open("resultats_comptage.json", "w") as f:

    json.dump(resultats, f, indent=4)

print("\nAnalyse terminee")
print("Total entrees :", entrees)
print("Total sorties :", sorties)
print("Resultats : resultats_comptage.json")

