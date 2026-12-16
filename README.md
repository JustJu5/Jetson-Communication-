# Supervision d'une zone industrielle par vision embarquée

Projet d'équipe — Polytech Dijon, spécialité Systèmes Embarqués.

Trois cartes **Seeed reComputer J30 (NVIDIA Jetson Orin Nano)** se partagent le travail pour observer une zone industrielle : présence des opérateurs, déplacements, postures, regroupements. Tout le traitement reste **en local**, sur les cartes : aucune image ne part vers Internet.

Le traitement est **différé**, pas en temps réel : la vidéo est d'abord enregistrée, puis analysée, puis affichée.

## Architecture

Chaque carte a un seul rôle, et elles se passent le travail dans un ordre fixe : **acquisition → traitement → restitution**.

```mermaid
flowchart LR
    CAM(["Webcam USB"]) --> J1

    subgraph J1["Jetson 1 · Acquisition"]
        direction TB
        A1["Capture vidéo"] --> A2["Détection YOLO<br/>comptage + posture"]
        A2 --> A3["Vidéo enregistrée<br/>+ photo toutes les 50 images"]
    end

    subgraph J2["Jetson 2 · Traitement"]
        direction TB
        B1["Suivi ByteTrack<br/>un ID par personne"] --> B2["Analyses<br/>comptage, présence, postures,<br/>immobilité, vitesse, trajectoires,<br/>regroupements, heatmap, prédiction"]
        B2 --> B3["10 fichiers JSON<br/>+ 4 images PNG"]
    end

    subgraph J3["Jetson 3 · Restitution"]
        direction TB
        C1[("resultats_jetson2/")] --> C2["app.py + analyse.py<br/>serveur Flask"]
        C2 --> C3["Rapport web<br/>port 5000"]
    end

    J1 -- "vidéo" --> J2
    J2 -- "JSON + PNG · SSH" --> J3
    J3 --> U(["Navigateur<br/>sur le réseau local"])
```

### Déroulement d'un lot

1. **Jetson 1** filme la zone avec la webcam, détecte les personnes avec YOLO, estime leur posture à partir de la forme de la boîte et enregistre la vidéo.
2. La vidéo est transférée à **Jetson 2**.
3. **Jetson 2** rejoue la vidéo image par image : ByteTrack donne à chaque personne un identifiant stable, puis chaque analyse écrit son résultat dans un fichier JSON, et quatre visualisations sont tracées en PNG.
4. Jetson 2 copie ces fichiers par **SSH** dans `/home/nvidia/Documents/resultats_jetson2/` sur Jetson 3. Ce dossier est le seul point de contact entre les deux cartes.
5. **Jetson 3** lit le dossier, met en forme les résultats (indicateurs, graphiques, tableaux) et les sert sur une page web. La page vérifie toutes les 10 secondes si un nouveau lot est arrivé et se met à jour seule.

### Rôle de chaque carte

| Carte | Code | Entrée | Sortie |
|---|---|---|---|
| Jetson 1 · Acquisition | `Jetson1.py` | Flux de la webcam | Vidéo enregistrée, photos, comptage et posture par image |
| Jetson 2 · Traitement | `Jetson2.py` | Vidéo de Jetson 1 | 10 fichiers `resultats_*.json` + 4 images PNG |
| Jetson 3 · Restitution | `Jetson3/` | Dossier `resultats_jetson2/` | Rapport web sur le port 5000 |

### Choix de conception

- **Traitement différé.** Enregistrer d'abord puis analyser permet à Jetson 2 de prendre le temps nécessaire pour chaque image, sans perdre de données si le calcul est plus lent que la caméra.
- **Échange par fichiers.** Jetson 2 et Jetson 3 ne dépendent pas l'une de l'autre : chacune peut redémarrer sans bloquer l'autre, et un lot reçu reste consultable.
- **Tout en local.** Les images et les résultats restent sur le réseau du site, ce qui protège la vie privée des opérateurs.

## Matériel et logiciel

- 3 × reComputer J30 (Jetson Orin Nano), JetPack 6, Ubuntu 22.04, Python 3.10
- 1 webcam USB sur Jetson 1
- Les trois cartes sur le même réseau local

## Résultats produits par Jetson 2

Jetson 2 copie ces fichiers par SSH dans `/home/nvidia/Documents/resultats_jetson2/` sur Jetson 3 :

| Fichier | Contenu |
|---|---|
| `resultats_tracking.json` | Personnes détectées et suivies, image par image |
| `resultats_comptage.json` | Entrées et sorties à travers une ligne virtuelle |
| `resultats_presence.json` | Durée de présence de chaque opérateur |
| `resultats_postures.json` | Posture observée (debout, assis, allongé) par opérateur et par image |
| `resultats_immobilite.json` | Périodes d'immobilité |
| `resultats_vitesse.json` | Vitesse de déplacement (px/s) |
| `resultats_trajectoires.json` | Positions successives de chaque opérateur |
| `resultats_regroupements.json` | Groupes de personnes proches (DBSCAN) |
| `resultats_heatmap.json` | Zones les plus fréquentées |
| `resultats_prediction.json` | Positions prédites (filtre de Kalman) |
| `heatmap.png`, `trajectoires.png`, `regroupements.png`, `prediction.png` | Visualisations correspondantes |

## Lancer le dashboard (Jetson 3)

```bash
cd Jetson3
pip3 install -r requirements.txt
./get_vendor.sh          # télécharge Chart.js une fois (inutile s'il est déjà dans static/vendor)
python3 app.py
```

Puis ouvrir `http://localhost:5000` sur Jetson 3, ou `http://<IP de Jetson 3>:5000` depuis un autre poste du réseau.

Le dossier lu se règle dans `Jetson3/config.py`. La page vérifie toutes les 10 secondes si un nouveau lot est arrivé et se met à jour toute seule. Chaque indicateur affiche le fichier et le champ dont il vient. Les détails sont dans `Jetson3/README.md`.

## Exemple de résultats (essai du 16/12/2026)

39 images analysées · 2 opérateurs suivis · 2 entrées / 2 sorties · présence moyenne 11 s (max 22 s) · vitesse moyenne 47,2 px/s · aucune posture allongée.

## Limites connues et pistes d'amélioration

- **Détections en double.** Une même personne reçoit parfois deux boîtes : `personnes_detectees` alterne entre 1 et 2 alors que `personnes_suivies` reste à 1. Cela gonfle le nombre de regroupements. Piste : relever le seuil de confiance YOLO ou resserrer le NMS.
- **Posture instable.** Estimée à partir du rapport hauteur/largeur de la boîte, elle passe d'« assis » à « debout » d'une image à l'autre. Piste : ne valider une posture qu'après 3 images consécutives identiques, ou utiliser un modèle de pose.
- **Cadrage.** Les positions sont presque toujours à y ≈ 479, soit le bas de l'image (480 px) : les pieds sortent du champ, ce qui aplatit les trajectoires. Piste : placer la caméra plus haut ou plus loin.
- **Unités.** Vitesses et distances sont en pixels. Un étalonnage de la caméra permettrait de passer en mètres.
