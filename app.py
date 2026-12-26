import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
from statistics import median, mean

from flask import Flask, request, redirect, url_for, render_template_string

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "jetx-predictor-secret")

DB_PATH = os.environ.get("JETX_DB_PATH", "/tmp/jetx_history.db")
TZ = ZoneInfo("Africa/Abidjan")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                multiplier REAL NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def get_results():
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM results ORDER BY id DESC LIMIT 500"
        ).fetchall()


PAGE = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JETX PREDICTOR PRO</title>

<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    padding: 15px;
    background: #06101e;
    color: #eef5ff;
    font-family: Arial, sans-serif;
}

.container {
    max-width: 650px;
    margin: auto;
}

header {
    text-align: center;
    padding: 18px 5px;
}

h1 {
    color: #38bdf8;
    font-size: 27px;
    margin: 5px;
    text-shadow: 0 0 15px #0284c7;
}

.subtitle {
    color: #a9bad0;
    font-size: 14px;
}

.card {
    background: #122238;
    border: 1px solid #29425e;
    border-radius: 15px;
    padding: 18px;
    margin: 15px 0;
    box-shadow: 0 5px 20px rgba(0, 0, 0, 0.2);
}

.robot-zone {
    height: 265px;
    position: relative;
    overflow: hidden;
    border-radius: 16px;
    background:
        radial-gradient(ellipse at center bottom,
        #123e67 0%, #0a1c32 48%, #06101e 100%);
    border: 1px solid #24527b;
    display: flex;
    align-items: flex-end;
    justify-content: center;
}

/* Lumière au sol */
.robot-zone::before {
    content: "";
    position: absolute;
    bottom: 15px;
    width: 145px;
    height: 20px;
    background: #38bdf8;
    opacity: 0.22;
    filter: blur(18px);
    border-radius: 50%;
    animation: groundGlow 2.5s ease-in-out infinite;
}

/* Halo lumineux derrière le robot */
.robot-zone::after {
    content: "";
    position: absolute;
    width: 170px;
    height: 170px;
    bottom: 45px;
    border-radius: 50%;
    background: radial-gradient(
        circle,
        rgba(56, 189, 248, 0.20),
        transparent 70%
    );
    animation: haloPulse 3s ease-in-out infinite;
}

.robot {
    position: absolute;
    bottom: 25px;
    width: 150px;
    height: 175px;
    object-fit: contain;
    z-index: 3;
    animation:
        robotFlight 5s ease-in-out infinite,
        robotGlow 2.5s ease-in-out infinite;
    filter: drop-shadow(0 0 12px #38bdf8);
    will-change: transform, filter;
}

.flight-light {
    position: absolute;
    bottom: 15px;
    width: 35px;
    height: 105px;
    background: linear-gradient(
        to top,
        transparent,
        #38bdf8,
        #ffffff
    );
    opacity: 0.7;
    filter: blur(12px);
    border-radius: 50%;
    z-index: 2;
    animation: lightFlight 5s ease-in-out infinite;
}

.robot-caption {
    position: absolute;
    top: 12px;
    left: 0;
    right: 0;
    text-align: center;
    color: #7dd3fc;
    font-size: 13px;
    font-weight: bold;
    letter-spacing: 2px;
    z-index: 4;
    animation: captionGlow 2s ease-in-out infinite;
}

/* Décollage, vol et atterrissage */
@keyframes robotFlight {
    0%, 100% {
        transform: translateY(0) scale(1);
    }

    12% {
        transform: translateY(-12px) scale(1.02);
    }

    30% {
        transform: translateY(-55px) scale(0.98);
    }

    45%, 58% {
        transform: translateY(-105px) scale(0.92);
    }

    72% {
        transform: translateY(-65px) scale(0.96);
    }

    88% {
        transform: translateY(-8px) scale(1.01);
    }
}

/* Intensité lumineuse du robot */
@keyframes robotGlow {
    0%, 100% {
        filter:
            brightness(1)
            drop-shadow(0 0 10px #38bdf8);
    }

    45%, 60% {
        filter:
            brightness(1.35)
            drop-shadow(0 0 25px #38bdf8)
            drop-shadow(0 0 12px #ffffff);
    }
}

/* Rayon lumineux pendant le vol */
@keyframes lightFlight {
    0%, 100% {
        opacity: 0.10;
        height: 25px;
    }

    25% {
        opacity: 0.45;
        height: 65px;
    }

    45%, 60% {
        opacity: 0.95;
        height: 135px;
    }

    80% {
        opacity: 0.4;
        height: 60px;
    }
}

/* Lumière au sol */
@keyframes groundGlow {
    0%, 100% {
        opacity: 0.15;
        transform: scaleX(0.8);
    }

    50% {
        opacity: 0.65;
        transform: scaleX(1.3);
    }
}

/* Halo derrière le robot */
@keyframes haloPulse {
    0%, 100% {
        opacity: 0.35;
        transform: scale(0.8);
    }

    50% {
        opacity: 1;
        transform: scale(1.15);
    }
}

/* Texte lumineux */
@keyframes captionGlow {
    0%, 100% {
        opacity: 0.65;
        text-shadow: 0 0 3px #38bdf8;
    }

    50% {
        opacity: 1;
        text-shadow: 0 0 15px #38bdf8;
    }
}

.big {
    font-size: 38px;
    color: #38bdf8;
    font-weight: bold;
    text-align: center;
    margin: 12px;
}

button {
    background: linear-gradient(135deg, #0284c7, #075985);
    color: white;
    border: 0;
    border-radius: 9px;
    padding: 14px;
    width: 100%;
    font-weight: bold;
    font-size: 16px;
    cursor: pointer;
}

button:active {
    transform: scale(0.98);
}

input {
    width: 100%;
    padding: 14px;
    border-radius: 8px;
    border: 1px solid #45617e;
    background: #07111f;
    color: white;
    margin: 10px 0;
    font-size: 16px;
}

.stat {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 0;
    border-bottom: 1px solid #29425e;
}

.small {
    font-size: 12px;
    color: #9fb2c9;
    line-height: 1.5;
}

li {
    padding: 7px 0;
}

.status {
    color: #fbbf24;
    text-align: center;
    font-size: 12px;
    margin-top: 12px;
}

@media (prefers-reduced-motion: reduce) {
    .robot,
    .flight-light,
    .robot-zone::before,
    .robot-zone::after,
    .robot-caption {
        animation: none;
    }
}
</style>
</head>

<body>
<div class="container">

<header>
    <h1>🤖 JETX PREDICTOR PRO</h1>
    <div class="subtitle">
        Analyse statistique JetX — 1WIN Côte d'Ivoire
    </div>
</header>

<div class="robot-zone">
    <div class="robot-caption">ROBOT EN ANALYSE</div>
    <div class="flight-light"></div>
    <img
        class="robot"
        src="/static/mascotte.svg"
        alt="Robot JETX PREDICTOR PRO"
    >
</div>

<div class="card">
    <h2>PRÉDICTION STATISTIQUE</h2>
    <div class="big">{{ prediction }}</div>
    <p class="small">
        Médiane des 100 derniers multiplicateurs enregistrés.
        Cette valeur décrit l'historique et ne prédit pas le prochain tour.
    </p>
    <div class="status">ANIMATION DU ROBOT EN COURS</div>
</div>

<div class="card">
    <h2>Enregistrer un résultat</h2>
    <form method="POST" action="/ajouter">
        <input
            type="number"
            name="multiplier"
            step="0.01"
            min="1"
            placeholder="Exemple : 2.45"
            required
        >
        <button type="submit">
            ENREGISTRER LE RÉSULTAT
        </button>
    </form>
</div>

<div class="card">
    <h2>Statistiques historiques</h2>

    <div class="stat">
        <span>Résultats enregistrés</span>
        <strong>{{ total }}</strong>
    </div>

    <div class="stat">
        <span>Moyenne historique</span>
        <strong>{{ moyenne }}</strong>
    </div>

    <div class="stat">
        <span>Minimum</span>
        <strong>{{ minimum }}</strong>
    </div>

    <div class="stat">
        <span>Maximum</span>
        <strong>{{ maximum }}</strong>
    </div>

    <div class="stat">
        <span>Fréquence ≥ 2x</span>
        <strong>{{ frequence }}</strong>
    </div>

    <div class="stat">
        <span>Qualité de l'échantillon</span>
        <strong>{{ confiance }}</strong>
    </div>
</div>

<div class="card">
    <h2>Derniers résultats enregistrés</h2>

    {% if results %}
    <ol>
        {% for r in results %}
        <li>
            {{ "%.2f"|format(r["multiplier"]) }}x
            — {{ r["created_at"] }}
        </li>
        {% endfor %}
    </ol>
    {% else %}
    <p>Aucun résultat enregistré pour le moment.</p>
    {% endif %}
</div>

<p class="small">
    Source : saisie manuelle.
    Aucun collecteur automatique n'est connecté.
    Les jeux Crash sont aléatoires.
    Les statistiques historiques ne garantissent aucun résultat futur.
</p>

</div>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def accueil():
    results = get_results()
    values = [float(r["multiplier"]) for r in results]
    total = len(values)

    prediction = (
        f"{median(values[:100]):.2f}x"
        if values else "En attente"
    )

    moyenne = f"{mean(values):.2f}x" if values else "—"
    minimum = f"{min(values):.2f}x" if values else "—"
    maximum = f"{max(values):.2f}x" if values else "—"

    frequence = (
        f"{sum(v >= 2 for v in values) / total * 100:.1f}%"
        if total else "—"
    )

    if total < 30:
        confiance = "Faible"
    elif total < 100:
        confiance = "Moyenne"
    else:
        confiance = "Échantillon important"

    return render_template_string(
        PAGE,
        results=results,
        prediction=prediction,
        total=total,
        moyenne=moyenne,
        minimum=minimum,
        maximum=maximum,
        frequence=frequence,
        confiance=confiance
    )


@app.route("/ajouter", methods=["POST"])
def ajouter():
    try:
        valeur = float(request.form.get("multiplier", ""))

        if not 1 <= valeur <= 100000:
            return "Valeur invalide.", 400

        maintenant = datetime.now(TZ).strftime(
            "%d/%m/%Y %H:%M:%S"
        )

        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO results (multiplier, created_at)
                VALUES (?, ?)
                """,
                (valeur, maintenant)
            )

        return redirect(url_for("accueil"))

    except (ValueError, TypeError):
        return "Veuillez saisir un multiplicateur valide.", 400


@app.route("/api/status")
def status():
    return {
        "application": "JETX PREDICTOR PRO",
        "status": "OK",
        "plateforme": "1WIN Côte d'Ivoire",
        "jeu": "JetX",
        "source_donnees": "Saisie manuelle",
        "collecteur_connecte": False,
        "robot_animation": True
    }


init_db()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
    
