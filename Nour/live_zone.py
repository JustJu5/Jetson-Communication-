from flask import Flask, render_template_string

import json

app = Flask(__name__)

@app.route("/")

def accueil():

    with open("zone.json", "r") as f:

        zone = json.load(f)

    return render_template_string("""
<h2>Smart Surveillance - Zone interdite</h2>
<div style="position:relative; width:640px; max-width:100%;">
<img src="http://10.169.196.211:8000/video"

             style="width:100%; display:block;">
<svg viewBox="0 0 640 480"

             preserveAspectRatio="none"

             style="position:absolute; top:0; left:0;

                    width:100%; height:100%;

                    pointer-events:none;">
<rect x="{{ zone.x }}"

                  y="{{ zone.y }}"

                  width="{{ zone.largeur }}"

                  height="{{ zone.hauteur }}"

                  fill="red"

                  fill-opacity="0.15"

                  stroke="red"

                  stroke-width="3"/>
<text x="{{ zone.x }}"

                  y="{{ [20, zone.y - 10] | max }}"

                  fill="red"

                  font-size="18"

                  font-weight="bold">

                ZONE INTERDITE
</text>
</svg>
</div>

    """, zone=zone)

if __name__ == "__main__":

    app.run(host="127.0.0.1", port=5001)
 
