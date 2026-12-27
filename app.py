import os
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "jetx-predictor")

HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JETX PREDICTOR PRO</title>

<style>
* { box-sizing: border-box; }

body {
    margin: 0;
    background: #080d18;
    color: white;
    font-family: Arial, sans-serif;
}

header {
    text-align: center;
    padding: 25px 10px;
    background: #111b2c;
    border-bottom: 2px solid #e52d35;
}

header h1 {
    color: #ff3944;
    font-size: 25px;
    margin: 0;
}

header p {
    color: #aebbd0;
    font-size: 13px;
}

.container {
    max-width: 500px;
    margin: auto;
    padding: 15px;
}

.card {
    background: #121e31;
    border: 1px solid #263852;
    border-radius: 15px;
    padding: 20px;
    margin-bottom: 15px;
    text-align: center;
}

.section-title {
    color: #ff5059;
    font-size: 13px;
    font-weight: bold;
    letter-spacing: 1px;
}

.multiplier {
    font-size: 48px;
    font-weight: bold;
    color: #ff424d;
    margin: 15px 0;
}

.waiting {
    color: #ffc45c;
    font-weight: bold;
    font-size: 15px;
}

.info {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
}

.info div {
    background: #1b2b43;
    border-radius: 10px;
    padding: 15px 5px;
}

.info strong {
    display: block;
    color: #aebbd0;
    font-size: 12px;
    margin-bottom: 9px;
}

.info span {
    font-size: 23px;
    font-weight: bold;
}

#clock {
    color: #54e6a0;
    font-size: 25px;
    font-weight: bold;
}

.robot-area {
    height: 155px;
    overflow: hidden;
    position: relative;
    background: #0b1423;
    border-radius: 12px;
}

.robot {
    position: absolute;
    left: -85px;
    top: 55px;
    font-size: 55px;
    animation: flight 5s linear infinite;
    filter: drop-shadow(0 0 10px #ff3944);
}

@keyframes flight {
    0% {
        left: -85px;
        top: 90px;
        transform: rotate(-8deg);
    }
    50% {
        left: 50%;
        top: 20px;
        transform: rotate(-8deg);
    }
    100% {
        left: 110%;
        top: 0;
        transform: rotate(-8deg);
    }
}

.status {
    color: #ffc45c;
    font-size: 13px;
    line-height: 1.6;
}

footer {
    text-align: center;
    padding: 20px;
    color: #718198;
    font-size: 11px;
}
</style>
</head>

<body>

<header>
    <h1>JETX PREDICTOR PRO</h1>
    <p>Analyse statistique — 1WIN Côte d'Ivoire</p>
</header>

<div class="container">

    <div class="card">
        <div class="section-title">ROBOT ANALYSTE</div>
        <div class="robot-area">
            <div class="robot">🤖</div>
        </div>
        <p class="status">Robot en mouvement — système actif</p>
    </div>

    <div class="card">
        <div class="section-title">PRÉDICTION JETX</div>

        <div class="multiplier">--</div>

        <div class="waiting">
            EN ATTENTE DES DONNÉES RÉELLES
        </div>

        <p class="status">
            Aucune prédiction statistique disponible
            sans résultats réels de JetX.
        </p>
    </div>

    <div class="card">
        <div class="section-title">HEURE ET MINUTE</div>

        <div style="margin:18px 0">
            <strong>HEURE ACTUELLE</strong>
            <div id="clock">--:--:--</div>
        </div>

        <div class="info">
            <div>
                <strong>HEURE DE DÉPART</strong>
                <span>--:--</span>
            </div>

            <div>
                <strong>MINUTE DE JEU</strong>
                <span>--</span>
            </div>
        </div>

        <p class="status">
            Les horaires seront calculés lorsque
            les données en direct seront disponibles.
        </p>
    </div>

    <div class="card">
        <div class="section-title">ÉTAT DU SYSTÈME</div>
        <p>Plateforme : <b>1WIN</b></p>
        <p>Jeu : <b>JetX</b></p>
        <p>Collecteur : <span style="color:#ffc45c">Non connecté</span></p>
        <p>Historique : <span style="color:#ffc45c">En attente</span></p>
        <p>Analyse : <span style="color:#ffc45c">En attente</span></p>
    </div>

</div>

<footer>
JETX PREDICTOR PRO © 2026<br>
Les multiplicateurs futurs ne sont pas garantis.
</footer>

<script>
function updateClock() {
    const now = new Date();

    document.getElementById("clock").textContent =
        new Intl.DateTimeFormat("fr-FR", {
            timeZone: "Africa/Abidjan",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit"
        }).format(now);
}

updateClock();
setInterval(updateClock, 1000);
</script>

</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/api/status")
def status():
    return jsonify({
        "application": "JETX PREDICTOR PRO",
        "version": "1.0",
        "status": "OK",
        "plateforme": "1WIN",
        "jeu": "JetX",
        "collecteur_connecte": False,
        "source_donnees": "Non configuree",
        "prediction_disponible": False,
        "heure": datetime.now(
            ZoneInfo("Africa/Abidjan")
        ).strftime("%H:%M:%S")
    })


@app.route("/api/prediction")
def prediction():
    return jsonify({
        "disponible": False,
        "multiplicateur": None,
        "heure_depart": None,
        "minute_jeu": None,
        "message": "En attente d'une source de resultats JetX en direct."
    })


@app.route("/health")
def health():
    return jsonify({"status": "OK"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
    
