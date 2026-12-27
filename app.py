import os
import re
import time
import json
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
from html.parser import HTMLParser

from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

SOURCE_URL = "https://spinlytics.com/en/stats/jetx/"
CACHE_SECONDS = 45

last_fetch = 0
demo_data = {
    "results": [],
    "updated": None,
    "status": "En attente"
}


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())

    def get_text(self):
        return " ".join(self.parts)


def collect_jetx_demo():
    global last_fetch, demo_data

    if time.time() - last_fetch < CACHE_SECONDS:
        return demo_data

    try:
        req = urllib.request.Request(
            SOURCE_URL,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "text/html"
            }
        )

        with urllib.request.urlopen(req, timeout=15) as response:
            html = response.read().decode(
                "utf-8", errors="replace"
            )

        parser = PageText()
        parser.feed(html)
        page = parser.get_text()

        match = re.search(
            r"Latest rounds\s+(.*?)\s+RTP",
            page,
            re.IGNORECASE
        )

        if not match:
            raise ValueError(
                "Section des derniers résultats introuvable."
            )

        values = re.findall(
            r"(?<![\d.])(\d+(?:,\d{3})*(?:\.\d+)?)x",
            match.group(1)
        )

        results = [
            float(value.replace(",", ""))
            for value in values
        ]

        if not results:
            raise ValueError("Aucun multiplicateur trouvé.")

        demo_data = {
            "results": results[:24],
            "updated": datetime.now(
                ZoneInfo("Africa/Abidjan")
            ).strftime("%H:%M:%S"),
            "status": "Données publiques récupérées",
            "source": "Spinlytics — démo JetX"
        }

        last_fetch = time.time()

    except Exception as error:
        if not demo_data["results"]:
            demo_data["status"] = (
                "Collecte indisponible : " + str(error)
            )

    return demo_data


HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport"
 content="width=device-width, initial-scale=1">

<title>JETX PREDICTOR PRO</title>

<style>
* {box-sizing:border-box}

body {
    margin:0;
    background:#080d18;
    color:white;
    font-family:Arial,sans-serif;
}

header {
    background:#111b2c;
    border-bottom:2px solid #ed303b;
    text-align:center;
    padding:22px 10px;
}

header h1 {
    color:#ff414b;
    margin:0;
    font-size:25px;
}

header p {
    color:#aab8ca;
    font-size:13px;
}

.container {
    max-width:500px;
    margin:auto;
    padding:15px;
}

.card {
    background:#121e31;
    border:1px solid #263852;
    border-radius:15px;
    padding:18px;
    margin-bottom:15px;
}

.center {text-align:center}

.title {
    color:#ff5059;
    font-size:13px;
    font-weight:bold;
    letter-spacing:1px;
}

.robot-area {
    height:140px;
    background:#091321;
    border-radius:12px;
    overflow:hidden;
    position:relative;
    margin-top:12px;
}

.robot {
    position:absolute;
    left:-75px;
    top:90px;
    font-size:50px;
    filter:drop-shadow(0 0 12px red);
    animation:flight 5s linear infinite;
}

@keyframes flight {
    0% {left:-75px;top:90px}
    50% {left:48%;top:25px}
    100% {left:110%;top:-5px}
}

.clock {
    font-size:27px;
    color:#52e6a0;
    font-weight:bold;
    margin:12px;
}

.status {
    color:#ffc45c;
    font-size:13px;
    line-height:1.6;
}

.grid {
    display:grid;
    grid-template-columns:1fr 1fr;
    gap:10px;
}

.cell {
    background:#1b2b43;
    padding:14px 5px;
    text-align:center;
    border-radius:10px;
}

.cell strong {
    display:block;
    color:#aebbd0;
    font-size:11px;
    margin-bottom:8px;
}

.cell span {
    font-size:22px;
    font-weight:bold;
}

.results {
    display:grid;
    grid-template-columns:repeat(4,1fr);
    gap:8px;
    margin-top:12px;
}

.result {
    background:#1b2b43;
    padding:10px 3px;
    border-radius:8px;
    text-align:center;
    color:#55e6a0;
    font-weight:bold;
    font-size:13px;
}

.small {
    font-size:12px;
    color:#aebbd0;
}

.big {
    font-size:30px;
    font-weight:bold;
    color:#55e6a0;
    margin:12px;
}

footer {
    color:#718198;
    text-align:center;
    padding:20px;
    font-size:11px;
}
</style>
</head>

<body>

<header>
    <h1>JETX PREDICTOR PRO</h1>
    <p>Analyse automatique — JetX</p>
</header>

<div class="container">

    <div class="card center">
        <div class="title">ROBOT ANALYSTE</div>
        <div class="robot-area">
            <div class="robot">🤖</div>
        </div>
        <p class="status">Robot en mouvement</p>
    </div>

    <div class="card center">
        <div class="title">HORLOGE AUTOMATIQUE</div>
        <div class="clock" id="clock">--:--:--</div>
    </div>

    <div class="card">
        <div class="title">MODE TEST — DÉMO JETX</div>

        <p class="status" id="status">
            Connexion à la source publique...
        </p>

        <div class="grid">
            <div class="cell">
                <strong>DERNIER MULTIPLICATEUR DÉMO</strong>
                <span id="latest">--</span>
            </div>

            <div class="cell">
                <strong>MOYENNE OBSERVÉE</strong>
                <span id="average">--</span>
            </div>

            <div class="cell">
                <strong>RÉSULTATS ≥ 2x</strong>
                <span id="frequency">--</span>
            </div>

            <div class="cell">
                <strong>COLLECTE</strong>
                <span id="updated">--</span>
            </div>
        </div>

        <div class="title" style="margin-top:20px">
            DERNIERS MULTIPLICATEURS DÉMO
        </div>

        <div class="results" id="results">
            <span class="small">En attente...</span>
        </div>
    </div>

    <div class="card">
        <div class="title">MODE 1WIN — RÉEL</div>

        <p>Plateforme : <b>1WIN Côte d'Ivoire</b></p>
        <p>Jeu : <b>JetX</b></p>
        <p>Collecteur : <span style="color:#ffc45c">
            Non connecté
        </span></p>

        <p class="small">
            Les résultats de la démo ne sont pas ceux
            des manches réelles de 1WIN.
        </p>
    </div>

    <div class="card center">
        <div class="title">ANALYSE PRÉDICTIVE</div>
        <div class="big">NON DISPONIBLE</div>
        <p class="small">
            Les statistiques historiques ne permettent
            pas de connaître le prochain multiplicateur.
        </p>
    </div>

</div>

<footer>
JETX PREDICTOR PRO © 2026<br>
Source test : Spinlytics — démo publique JetX
</footer>

<script>
function clock() {
    document.getElementById("clock").textContent =
        new Intl.DateTimeFormat("fr-FR", {
            timeZone:"Africa/Abidjan",
            hour:"2-digit",
            minute:"2-digit",
            second:"2-digit"
        }).format(new Date());
}

async function collect() {
    try {
        const response = await fetch("/api/demo");
        const data = await response.json();

        document.getElementById("status").textContent =
            data.status;

        if (!data.results || data.results.length === 0) {
            return;
        }

        const values = data.results;
        const average =
            values.reduce((a,b)=>a+b,0)/values.length;

        const frequency =
            values.filter(x=>x>=2).length/values.length*100;

        document.getElementById("latest").textContent =
            values[0].toFixed(2)+"x";

        document.getElementById("average").textContent =
            average.toFixed(2)+"x";

        document.getElementById("frequency").textContent =
            frequency.toFixed(1)+"%";

        document.getElementById("updated").textContent =
            data.updated || "--";

        const results = document.getElementById("results");
        results.replaceChildren();

        values.forEach(value => {
            const item = document.createElement("div");
            item.className = "result";
            item.textContent = value.toFixed(2)+"x";
            results.appendChild(item);
        });

    } catch(error) {
        document.getElementById("status").textContent =
            "Erreur de connexion au collecteur.";
    }
}

clock();
setInterval(clock,1000);

collect();
setInterval(collect,60000);
</script>

</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/api/demo")
def api_demo():
    return jsonify(collect_jetx_demo())


@app.route("/api/status")
def api_status():
    return jsonify({
        "application": "JETX PREDICTOR PRO",
        "version": "2.0",
        "status": "OK",
        "mode_test": "Demo JetX",
        "mode_reel": "Non connecte",
        "source": SOURCE_URL
    })


@app.route("/health")
def health():
    return jsonify({"status": "OK"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
    
