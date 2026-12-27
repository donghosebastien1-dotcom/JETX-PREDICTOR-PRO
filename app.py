import os
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo
from html.parser import HTMLParser

import urllib.request
from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

SOURCE_URL = "https://spinlytics.com/en/stats/jetx/"
CACHE_SECONDS = 45

cache = {
    "results": [],
    "updated": None,
    "status": "En attente",
    "source": "Spinlytics — démo JetX"
}
last_fetch = 0


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())

    def get_text(self):
        return " ".join(self.parts)


def collect_demo(force=False):
    global last_fetch, cache

    if not force and time.time() - last_fetch < CACHE_SECONDS:
        return cache

    try:
        request = urllib.request.Request(
            SOURCE_URL,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml"
            }
        )

        with urllib.request.urlopen(request, timeout=20) as response:
            html = response.read().decode(
                "utf-8", errors="replace"
            )

        parser = TextExtractor()
        parser.feed(html)
        text = parser.get_text()

        section = re.search(
            r"Latest\s+rounds(.*?)RTP",
            text,
            re.IGNORECASE | re.DOTALL
        )

        if not section:
            raise ValueError(
                "Section Latest rounds introuvable dans la page."
            )

        values = re.findall(
            r"(?<![\d.])(\d+(?:,\d{3})*(?:\.\d+)?)\s*[x×]",
            section.group(1),
            re.IGNORECASE
        )

        results = [
            float(value.replace(",", ""))
            for value in values
        ]

        if not results:
            raise ValueError(
                "Aucun multiplicateur reconnu dans Latest rounds."
            )

        cache = {
            "results": results[:24],
            "updated": datetime.now(
                ZoneInfo("Africa/Abidjan")
            ).strftime("%H:%M:%S"),
            "status": "Collecte réussie",
            "source": "Spinlytics — démo JetX"
        }

        last_fetch = time.time()

    except Exception as error:
        cache = {
            **cache,
            "status": "Collecte indisponible : " + str(error)
        }

    return cache


HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JETX PREDICTOR PRO</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#080d18;color:white;font-family:Arial}
header{text-align:center;background:#111b2c;padding:22px;border-bottom:2px solid #ef303b}
header h1{color:#ff414b;margin:0;font-size:25px}
header p{color:#aebbd0;font-size:13px}
.container{max-width:500px;margin:auto;padding:15px}
.card{background:#121e31;border:1px solid #263852;border-radius:15px;padding:18px;margin-bottom:15px}
.center{text-align:center}
.title{color:#ff5059;font-size:13px;font-weight:bold;letter-spacing:1px}
.robot-area{height:140px;background:#091321;border-radius:12px;overflow:hidden;position:relative;margin-top:12px}
.robot{position:absolute;left:-75px;top:90px;font-size:50px;animation:flight 5s linear infinite;filter:drop-shadow(0 0 12px red)}
@keyframes flight{0%{left:-75px;top:90px}50%{left:48%;top:25px}100%{left:110%;top:-5px}}
.clock{font-size:27px;color:#52e6a0;font-weight:bold;margin:12px}
.status{color:#ffc45c;font-size:13px;line-height:1.6}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.cell{background:#1b2b43;padding:14px 5px;text-align:center;border-radius:10px}
.cell strong{display:block;color:#aebbd0;font-size:11px;margin-bottom:8px}
.cell span{font-size:22px;font-weight:bold}
.results{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:12px}
.result{background:#1b2b43;padding:10px 3px;border-radius:8px;text-align:center;color:#55e6a0;font-weight:bold;font-size:13px}
.small{font-size:12px;color:#aebbd0}
.big{font-size:27px;font-weight:bold;color:#55e6a0;margin:12px}
button{background:#e93240;color:white;border:0;border-radius:9px;padding:13px;font-weight:bold;width:100%;margin-top:12px}
footer{text-align:center;padding:20px;color:#718198;font-size:11px}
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
<div class="robot-area"><div class="robot">🤖</div></div>
<p class="status">Robot en mouvement</p>
</div>

<div class="card center">
<div class="title">HORLOGE AUTOMATIQUE</div>
<div class="clock" id="clock">--:--:--</div>
</div>

<div class="card">
<div class="title">MODE TEST — DÉMO JETX</div>
<p class="status" id="status">Connexion...</p>
<div class="grid">
<div class="cell"><strong>DERNIER MULTIPLICATEUR</strong><span id="latest">--</span></div>
<div class="cell"><strong>MOYENNE OBSERVÉE</strong><span id="average">--</span></div>
<div class="cell"><strong>RÉSULTATS ≥ 2x</strong><span id="frequency">--</span></div>
<div class="cell"><strong>DERNIÈRE COLLECTE</strong><span id="updated">--</span></div>
</div>
<div class="title" style="margin-top:20px">DERNIERS MULTIPLICATEURS</div>
<div class="results" id="results">En attente...</div>
<button onclick="collect()">ACTUALISER LES RÉSULTATS</button>
</div>

<div class="card">
<div class="title">MODE 1WIN — RÉEL</div>
<p>Plateforme : <b>1WIN Côte d'Ivoire</b></p>
<p>Jeu : <b>JetX</b></p>
<p>Collecteur : <span style="color:#ffc45c">Non connecté</span></p>
<p class="small">Les données de démonstration ne sont pas les manches réelles de 1WIN.</p>
</div>

<div class="card center">
<div class="title">ANALYSE PRÉDICTIVE</div>
<div class="big">NON DISPONIBLE</div>
<p class="small">Aucun résultat futur ne peut être garanti par l'analyse historique.</p>
</div>
</div>
<footer>JETX PREDICTOR PRO © 2026</footer>

<script>
function updateClock(){
document.getElementById("clock").textContent=
new Intl.DateTimeFormat("fr-FR",{
timeZone:"Africa/Abidjan",
hour:"2-digit",minute:"2-digit",second:"2-digit"
}).format(new Date());
}

async function collect(){
const status=document.getElementById("status");
status.textContent="Récupération des données...";

try{
const response=await fetch("/api/demo?refresh=1");
const data=await response.json();

status.textContent=data.status;

if(!data.results || data.results.length===0) return;

const values=data.results;
const avg=values.reduce((a,b)=>a+b,0)/values.length;
const freq=values.filter(x=>x>=2).length/values.length*100;

document.getElementById("latest").textContent=values[0].toFixed(2)+"x";
document.getElementById("average").textContent=avg.toFixed(2)+"x";
document.getElementById("frequency").textContent=freq.toFixed(1)+"%";
document.getElementById("updated").textContent=data.updated||"--";

const container=document.getElementById("results");
container.replaceChildren();

values.forEach(value=>{
const item=document.createElement("div");
item.className="result";
item.textContent=value.toFixed(2)+"x";
container.appendChild(item);
});

}catch(error){
status.textContent="Erreur de connexion : "+error.message;
}
}

updateClock();
setInterval(updateClock,1000);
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
    force = "refresh" in __import__("flask").request.args
    return jsonify(collect_demo(force=force))


@app.route("/api/status")
def api_status():
    data = collect_demo()
    return jsonify({
        "application": "JETX PREDICTOR PRO",
        "version": "2.1",
        "status": "OK",
        "demo_collecteur": data["status"],
        "demo_resultats": len(data["results"]),
        "plateforme_reelle": "1WIN",
        "collecteur_1win": False
    })


@app.route("/health")
def health():
    return jsonify({"status": "OK"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
    
