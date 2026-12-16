
import subprocess
from pathlib import Path

# Configuration de Jetson 3
utilisateur = "nvidia"
ip_jetson3 = "10.169.196.207"

dossier_destination = (
    "/home/nvidia/Documents/resultats_jetson2/"
)

dossier_source = Path.home() / "Documents"

# Liste des fichiers a transmettre
fichiers = [
    "resultats_tracking.json",
    "resultats_presence.json",
    "resultats_comptage.json",
    "resultats_postures.json",
    "resultats_immobilite.json",
    "resultats_trajectoires.json",
    "resultats_vitesse.json",
    "resultats_prediction.json",
    "resultats_regroupements.json",
    "resultats_heatmap.json",
    "trajectoires.png",
    "prediction.png",
    "regroupements.png",
    "heatmap.png"
]

# Verification des fichiers
chemins = []

for fichier in fichiers:

    chemin = dossier_source / fichier

    if not chemin.is_file():

        print("Fichier manquant :", fichier)
        raise SystemExit(1)

    chemins.append(str(chemin))

    print("Fichier disponible :", fichier)

# Destination
destination = (
    f"{utilisateur}@{ip_jetson3}:"
    f"{dossier_destination}"
)

print("\nEnvoi vers Jetson 3...")

# Transmission des 14 fichiers
resultat = subprocess.run(
    ["scp"] + chemins + [destination]
)

if resultat.returncode == 0:

    print("\nTransmission reussie")
    print("Nombre fichiers envoyes :", len(chemins))
    print("Destination :", destination)

else:

    print("\nErreur de transmission")
    raise SystemExit(1)

