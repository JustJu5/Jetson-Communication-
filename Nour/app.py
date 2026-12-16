from flask import Flask, request, jsonify

import json

from pathlib import Path

app = Flask(__name__)

ZONE_FILE = Path(__file__).with_name("zone.json")

HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Zone interdite - Jetson 2</title>
<style>

body { font-family: Arial; margin: 30px; background: #f5f5f5; }

canvas { max-width: 100%; border: 2px solid #444;

         cursor: crosshair; touch-action: none; }

button { padding: 10px 20px; margin-top: 15px; }
</style>
</head>
<body>
<h2>Smart Surveillance - Zone interdite</h2>
<p>Choisis une image puis dessine la zone avec la souris.</p>
<input type="file" id="photo" accept="image/*">
<p><canvas id="canvas"></canvas></p>
<button onclick="enregistrer()">Enregistrer la zone</button>
<p id="message"></p>
<script>

const canvas = document.getElementById("canvas");

const ctx = canvas.getContext("2d");

const image = new Image();

let debut = null;

let zone = null;

document.getElementById("photo").onchange = function(e) {

    const fichier = e.target.files[0];

    if (!fichier) return;

    const url = URL.createObjectURL(fichier);

    image.onload = function() {

        canvas.width = image.naturalWidth;

        canvas.height = image.naturalHeight;

        zone = null;

        dessiner();

        URL.revokeObjectURL(url);

    };

    image.src = url;

};

function position(e) {

    const r = canvas.getBoundingClientRect();

    return {

        x: Math.max(0, Math.min(canvas.width,

            Math.round((e.clientX-r.left)*canvas.width/r.width))),

        y: Math.max(0, Math.min(canvas.height,

            Math.round((e.clientY-r.top)*canvas.height/r.height)))

    };

}

function dessiner() {

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    ctx.drawImage(image, 0, 0);

    if (zone) {

        ctx.fillStyle = "rgba(255,0,0,0.2)";

        ctx.fillRect(zone.x,zone.y,zone.width,zone.height);

        ctx.strokeStyle = "red";

        ctx.lineWidth = 3;

        ctx.strokeRect(zone.x,zone.y,zone.width,zone.height);

    }

}

canvas.onpointerdown = function(e) {

    if (!image.naturalWidth) return;

    debut = position(e);

    canvas.setPointerCapture(e.pointerId);

};

canvas.onpointermove = function(e) {

    if (!debut) return;

    const p = position(e);

    zone = {

        x: Math.min(debut.x,p.x),

        y: Math.min(debut.y,p.y),

        width: Math.abs(p.x-debut.x),

        height: Math.abs(p.y-debut.y)

    };

    dessiner();

};

canvas.onpointerup = function(e) {

    if (debut) canvas.onpointermove(e);

    debut = null;

};

async function enregistrer() {

    if (!zone || !zone.width || !zone.height) {

        alert("Dessine d'abord une zone.");

        return;

    }

    const resultat = await fetch("/save", {

        method: "POST",

        headers: {"Content-Type": "application/json"},

        body: JSON.stringify({

            ...zone,

            image_width: canvas.width,

            image_height: canvas.height

        })

    });

    document.getElementById("message").textContent =

        resultat.ok ? "Zone enregistree !" : "Erreur";

}
</script>
</body>
</html>

"""

@app.route("/")

def accueil():

    return HTML

@app.route("/save", methods=["POST"])

def sauvegarder():

    data = request.get_json(silent=True) or {}

    try:

        x, y, w, h, iw, ih = [

            int(data[k]) for k in (

                "x", "y", "width", "height",

                "image_width", "image_height"

            )

        ]

    except (KeyError, ValueError, TypeError):

        return jsonify(error="Coordonnees invalides"), 400

    if (iw <= 0 or ih <= 0 or w <= 0 or h <= 0

            or x < 0 or y < 0 or x+w > iw or y+h > ih):

        return jsonify(error="Zone invalide"), 400

    zone = {

        "nom": "zone_interdite",

        "x": x, "y": y,

        "largeur": w, "hauteur": h,

        "image_width": iw, "image_height": ih

    }

    ZONE_FILE.write_text(json.dumps(zone, indent=2))

    return jsonify(success=True)

if __name__ == "__main__":

    app.run(host="127.0.0.1", port=5000, debug=False)
 
