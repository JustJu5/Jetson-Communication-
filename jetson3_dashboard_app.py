"""Jetson 3 — dashboard des analyses de Jetson 2.

  Jetson 1 : enregistre la vidéo -> Jetson 2 : traitement -> fichiers (SSH) -> Jetson 3 : ce dashboard

Lancer :  python3 app.py     puis ouvrir http://<ip-jetson3>:5000
"""
import os

from flask import Flask, abort, jsonify, render_template, send_from_directory

import analyse
import config

app = Flask(__name__)

EXTENSIONS_SERVIES = (".json",) + analyse.EXT_IMAGES + analyse.EXT_VIDEOS


@app.route("/")
def page_rapport():
    return render_template("rapport.html", intervalle=config.INTERVALLE_VERIFICATION)


@app.route("/api/rapport")
def api_rapport():
    return jsonify(analyse.rapport())


@app.route("/api/signature")
def api_signature():
    return jsonify({"signature": analyse.signature()})


@app.route("/fichiers/<path:nom>")
def fichier(nom):
    # seuls les fichiers du dossier de résultats, avec une extension attendue, sont servis
    if os.path.splitext(nom)[1].lower() not in EXTENSIONS_SERVIES or "/" in nom or "\\" in nom:
        abort(404)
    return send_from_directory(config.DOSSIER_RESULTATS, nom, max_age=0)


if __name__ == "__main__":
    print("Dossier lu :", config.DOSSIER_RESULTATS,
          "" if os.path.isdir(config.DOSSIER_RESULTATS) else "  (INTROUVABLE : vérifiez config.py)")
    print("Dashboard : http://%s:%d" % (config.WEB_HOST, config.WEB_PORT))
    app.run(host=config.WEB_HOST, port=config.WEB_PORT, threaded=True)
