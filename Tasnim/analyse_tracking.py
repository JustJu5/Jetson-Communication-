
import csv

from tracking import suivre_personnes

fichier_entree = "historique_recu.csv"
fichier_sortie = "historique_tracking.csv"

detections = []
groupe_actuel = None
numero_image = 0

with open(fichier_entree, "r") as entree, \
     open(fichier_sortie, "w", newline="") as sortie:

    reader = csv.reader(entree)
    writer = csv.writer(sortie)

    writer.writerow([
        "image",
        "heure",
        "personnes_detectees",
        "personnes_suivies",
        "fps",
        "id",
        "x1",
        "y1",
        "x2",
        "y2",
        "conf",
        "position_x",
        "position_y"
    ])

    for ligne in reader:

        # Ignorer les anciennes donnees
        if len(ligne) != 9:
            detections = []
            groupe_actuel = None
            continue

        try:
            heure = ligne[0]
            personnes = int(ligne[1])
            fps = float(ligne[2])

            detection = {
                "x1": float(ligne[3]),
                "y1": float(ligne[4]),
                "x2": float(ligne[5]),
                "y2": float(ligne[6]),
                "conf": float(ligne[7])
            }

        except ValueError:
            detections = []
            groupe_actuel = None
            continue

        if personnes <= 0:
            detections = []
            groupe_actuel = None
            continue

        # Regrouper les personnes de la meme image
        cle = (heure, personnes, fps)

        if cle != groupe_actuel:
            detections = []
            groupe_actuel = cle

        detections.append(detection)

        if len(detections) == personnes:

            numero_image += 1

            # Attribution des ID avec ByteTrack
            resultats = suivre_personnes(detections)

            print("\nImage :", numero_image)
            print("Heure :", heure)
            print("Personnes detectees :", personnes)
            print("Personnes suivies :", len(resultats))

            if len(resultats) == 0:
                writer.writerow([
                    numero_image, heure, personnes,
                    0, fps, "", "", "", "", "",
                    "", "", ""
                ])

            for i in range(len(resultats)):

                identifiant = int(
                    resultats.tracker_id[i]
                )

                x1, y1, x2, y2 = resultats.xyxy[i]

                conf = float(
                    resultats.confidence[i]
                )

                position_x = (x1 + x2) / 2
                position_y = y2

                print("ID :", identifiant)
                print("Position :", position_x,
                      position_y)

                writer.writerow([
                    numero_image,
                    heure,
                    personnes,
                    len(resultats),
                    fps,
                    identifiant,
                    x1,
                    y1,
                    x2,
                    y2,
                    conf,
                    position_x,
                    position_y
                ])

            detections = []
            groupe_actuel = None

print("\nAnalyse terminee")
print("Images traitees :", numero_image)
print("Resultats :", fichier_sortie)
