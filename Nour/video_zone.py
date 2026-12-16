

import cv2
import json
import time
from collections import deque
from pathlib import Path
from flask import Flask, Response
app = Flask(__name__)
fichier = Path(__file__).with_name("zone.json")
zone = json.loads(fichier.read_text())
def images():
    cap = cv2.VideoCapture(0)
    cap.set(3, 640)
    cap.set(4, 480)
    if not cap.isOpened():
        print("Camera inaccessible")
        return
    historique = deque(maxlen=8)
    derniere_alerte = -100
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            H, W = frame.shape[:2]
            x = int(zone["x"] * W / zone["image_width"])
            y = int(zone["y"] * H / zone["image_height"])
            w = int(zone["largeur"] * W / zone["image_width"])
            h = int(zone["hauteur"] * H / zone["image_height"])
            x = max(0, min(x, W - 1))
            y = max(0, min(y, H - 1))
            w = max(1, min(w, W - x))
            h = max(1, min(h, H - y))
            roi = frame[y:y+h, x:x+w]
            gris = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
            gris = cv2.GaussianBlur(gris, (9, 9), 0)
            if len(historique) == 8:
                difference = cv2.absdiff(
                    gris, historique[0]
                )
                _, masque = cv2.threshold(
                    difference, 35, 255,
                    cv2.THRESH_BINARY
                )
                masque = cv2.morphologyEx(
                    masque, cv2.MORPH_OPEN,
                    cv2.getStructuringElement(
                        cv2.MORPH_RECT, (3, 3)
                    )
                )
                pixels = cv2.countNonZero(masque)
                seuil = max(300, int(w * h * 0.05))
                if pixels > seuil:
                    derniere_alerte = time.monotonic()
            historique.append(gris)
            if time.monotonic() - derniere_alerte < 0.7:
                cv2.rectangle(
                    frame, (x, y), (x+w, y+h),
                    (0, 0, 255), 3
                )
                cv2.putText(
                    frame, "ALERTE : ZONE INTERDITE",
                    (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (0, 0, 255), 2
                )
            cv2.putText(
                frame, "LIVE",
                (10, H-15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, (0, 255, 0), 2
            )
            ret, jpg = cv2.imencode(".jpg", frame)
            if ret:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n"
                    + jpg.tobytes() + b"\r\n"
                )
    finally:
        cap.release()
@app.route("/")
def accueil():
    return '<h2>Surveillance en direct</h2><img src="/video">'
@app.route("/video")
def video():
    return Response(
        images(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5003, debug=False)

