import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
from statistics import median, mean

from flask import (
    Flask, request, redirect, url_for,
    render_template_string, jsonify, flash
)

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY", "jetx-predictor-secret"
)

DB_PATH = os.environ.get("JETX_DB_PATH", "jetx_history.db")
TZ = ZoneInfo("Africa/Abidjan")


# ==========================================
# BASE DE DONNEES
# ==========================================

def now_local():
    return datetime.now(TZ)


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                multiplier REAL NOT NULL CHECK(multiplier > 0),
                created_at TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'Saisie manuelle'
            )
        """)


def get_results(limit=None):
    with db() as con:
        if limit:
            rows = con.execute(
                "SELECT * FROM results ORDER BY id DESC LIMIT ?",
                (limit,)
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM results ORDER BY id DESC"
            ).fetchall()

    return list(rows)


# ==========================================
# STATISTIQUES HISTORIQUES
# ==========================================

def stats_for(values):
    if not values:
        return None

    n = len(values)

    low = sum(v < 2 for v in values)
    mid = sum(2 <= v < 5 for v in values)
    high = sum(v >= 5 for v in values)

    return {
        "n": n,
        "mean": mean(values),
        "median": median(values),
        "min": min(values),
        "max": max(values),
        "low_pct": low * 100 / n,
        "mid_pct": mid * 100 / n,
        "high_pct": high * 100 / n
    }


# ==========================================
# INTERFACE DU TABLEAU DE BORD
# ==========================================

TEMPLATE = r"""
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
    padding: 18px 12px 35px;
    background: radial-gradient(
        circle at top, #192b4d, #050914 65%
    );
    color: #f5f7ff;
    font-family: Arial, sans-serif;
}

.container {
    max-width: 760px;
    margin: auto;
}

header {
    text-align: center;
    padding: 16px 8px;
}

header h1 {
    color: #ff4545;
    font-size: 27px;
    margin: 0 0 8px;
    letter-spacing: 1px;
    text-shadow: 0 0 15px #ff2020;
}

header p {
    color: #aab9d5;
    font-size: 13px;
}

.clock {
    color: #ff7777;
    font-size: 13px;
    margin-top: 10px;
}

.card {
    background: rgba(13, 25, 47, 0.95);
    border: 1px solid #263e65;
    border-radius: 17px;
    padding: 18px;
    margin: 15px 0;
    box-shadow: 0 8px 25px rgba(0,0,0,.25);
}

.card h2 {
    font-size: 16px;
    color: #ff7777;
    text-align: center;
    margin-top: 0;
}

/* =====================================
   ROBOT JETX : VOL HORIZONTAL ET VERTICAL
   ===================================== */

.robot-zone {
    position: relative;
    height: 190px;
    margin: 8px 0 15px;
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 15px;
    background:
        radial-gradient(ellipse, #182d50 0%, #071020 75%);
    border: 1px solid #344d70;
}

.robot-caption {
    position: absolute;
    top: 12px;
    width: 100%;
    text-align: center;
    color: #ff6262;
    font-size: 12px;
    font-weight: bold;
    letter-spacing: 2px;
    text-shadow: 0 0 10px red;
    z-index: 4;
}

/* Traînée lumineuse */

.flight-track {
    position: absolute;
    left: 5%;
    right: 5%;
    top: 55%;
    height: 3px;
    background: linear-gradient(
        90deg,
        transparent,
        #ff2525,
        #ffaaaa,
        #ff2525,
        transparent
    );
    box-shadow: 0 0 12px #ff2020;
    opacity: .65;
}

/* Lumière qui suit le robot */

.flight-light {
    position: absolute;
    width: 100px;
    height: 7px;
    left: 50%;
    top: 50%;
    margin-left: -50px;
    margin-top: 0;
    border-radius: 50%;
    background: #ff3333;
    filter: blur(9px);
    z-index: 1;
    animation: lightFlight 5s ease-in-out infinite;
}

/* Robot animé */

.robot {
    position: absolute;
    width: 112px;
    height: 112px;
    object-fit: contain;
    left: 50%;
    top: 50%;
    margin-left: -56px;
    margin-top: -48px;
    z-index: 2;

    filter: drop-shadow(0 0 12px #ff2020);

    animation: robotFlight 5s ease-in-out infinite;
    transform-origin: center center;
    will-change: transform;
}

/* Mouvement horizontal + montée + descente + inclinaison */

@keyframes robotFlight {
    0% {
        transform: translate(-105px, 12px) rotate(-8deg);
    }

    12% {
        transform: translate(-75px, 0px) rotate(-5deg);
    }

    25% {
        transform: translate(-35px, -12px) rotate(-3deg);
    }

    37% {
        transform: translate(35px, -18px) rotate(2deg);
    }

    50% {
        transform: translate(105px, -10px) rotate(7deg);
    }

    62% {
        transform: translate(75px, 5px) rotate(4deg);
    }

    75% {
        transform: translate(35px, 14px) rotate(-2deg);
    }

    87% {
        transform: translate(-35px, 20px) rotate(-6deg);
    }

    100% {
        transform: translate(-105px, 12px) rotate(-8deg);
    }
}

/* Traînée synchronisée avec le robot */

@keyframes lightFlight {
    0% {
        transform: translate(-105px, 12px);
        opacity: .5;
    }

    25% {
        transform: translate(-35px, -12px);
        opacity: .9;
    }

    50% {
        transform: translate(105px, -10px);
        opacity: .6;
    }

    75% {
        transform: translate(35px, 14px);
        opacity: .9;
    }

    100% {
        transform: translate(-105px, 12px);
        opacity: .5;
    }
}

/* Mouvement de propulsion lumineux */

.robot-zone::after {
    content: "";
    position: absolute;
    width: 35px;
    height: 35px;
    left: 50%;
    top: 50%;
    margin-left: -18px;
    margin-top: 10px;
    border-radius: 50%;
    background: radial-gradient(
        circle,
        rgba(255, 50, 50, .25),
        transparent 70%
    );
    animation: propulsionPulse .7s ease-in-out infinite alternate;
}

@keyframes propulsionPulse {
    from {
        opacity: .35;
        transform: scale(.7);
    }

    to {
        opacity: 1;
        transform: scale(1.5);
    }
}

@media (prefers-reduced-motion: reduce) {
    .robot,
    .flight-light,
    .robot-zone::after {
        animation: none;
    }
}

/* =====================================
   FENETRE DU RESULTAT
   ===================================== */

.result-window {
    text-align: center;
    padding: 17px;
    border: 1px solid #ff3939;
    border-radius: 14px;
    background: linear-gradient(135deg, #260d18, #10172c);
    box-shadow:
        0 0 18px rgba(255, 35, 35, .2),
        inset 0 0 15px rgba(255, 35, 35, .08);
}

.result-label {
    color: #ff8888;
    font-size: 12px;
    font-weight: bold;
    letter-spacing: 2px;
}

.big {
    color: #ff4545;
    font-size: 38px;
    font-weight: bold;
    margin: 12px 0;
    text-shadow: 0 0 18px #ff2525;
}

.small {
    color: #b8c5db;
    font-size: 12px;
    line-height: 1.6;
}

/* FORMULAIRE */

input {
    width: 100%;
    padding: 14px;
    border-radius: 10px;
    border: 1px solid #526987;
    background: #071020;
    color: white;
    font-size: 17px;
    margin: 10px 0;
}

button {
    width: 100%;
    padding: 14px;
    border: none;
    border-radius: 10px;
    background: linear-gradient(90deg, #b90020, #ff3535);
    color: white;
    font-size: 14px;
    font-weight: bold;
    cursor: pointer;
    box-shadow: 0 0 14px rgba(255, 30, 30, .3);
}

button:active {
    transform: scale(.98);
}

.message {
    text-align: center;
    color: #ffaaaa;
    font-size: 13px;
    margin: 10px 0;
}

/* STATISTIQUES */

.stats-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;
}

.stat {
    background: #101e35;
    border: 1px solid #2a4265;
    border-radius: 12px;
    padding: 13px 8px;
    text-align: center;
}

.stat-label {
    color: #aab9d5;
    font-size: 11px;
}

.stat-value {
    color: #ff7777;
    font-size: 22px;
    font-weight: bold;
    margin-top: 8px;
}

.bar {
    height: 9px;
    border-radius: 20px;
    background: #25354d;
    overflow: hidden;
    margin: 8px 0 15px;
}

.bar-fill {
    height: 100%;
    background: #ff4545;
    border-radius: 20px;
}

.line {
    color: #d4def0;
    font-size: 13px;
    margin: 12px 0;
}

.history-item {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    padding: 11px 4px;
    border-bottom: 1px solid #293a55;
    font-size: 12px;
}

.history-value {
    color: #ff7777;
    font-weight: bold;
}

footer {
    text-align: center;
    color: #8998b1;
    font-size: 11px;
    line-height: 1.6;
    margin-top: 22px;
}
</style>
</head>

<body>
<div class="container">

<header>
    <h1>🤖 JETX PREDICTOR PRO</h1>
    <p>Analyse statistique JetX — 1WIN Côte d'Ivoire</p>
    <div class="clock">
        Heure d'Abidjan : <span id="clock">--:--:--</span>
    </div>
</header>

{% with messages = get_flashed_messages() %}
{% if messages %}
    {% for m in messages %}
        <div class="message">{{ m }}</div>
    {% endfor %}
{% endif %}
{% endwith %}

<div class="card">
    <h2>ROBOT JETX EN VOL</h2>

    <div class="robot-zone">
        <div class="robot-caption">ROBOT EN ANALYSE</div>
        <div class="flight-track"></div>
        <div class="flight-light"></div>

        <img
            class="robot"
            src="/static/mascotte.svg"
            alt="Robot rouge JETX en vol"
        >
    </div>

    <div class="result-window">
        <div class="result-label">PRÉDICTION STATISTIQUE</div>

        <div class="big">
            {% if prediction is not none %}
                {{ "%.2f"|format(prediction) }}x
            {% else %}
                En attente
            {% endif %}
        </div>

        <p class="small">
            Médiane des {{ sample_n }} derniers résultats enregistrés.
            Cette valeur décrit l'historique et ne prédit pas le prochain tour.
        </p>
    </div>
</div>

<div class="card">
    <h2>ENREGISTRER UN RÉSULTAT</h2>

    <form action="/add" method="POST">
        <label for="multiplier" class="small">
            Multiplicateur observé
        </label>

        <input
            id="multiplier"
            type="text"
            name="multiplier"
            inputmode="decimal"
            placeholder="Exemple : 2.45"
            required
        >

        <button type="submit">
            ENREGISTRER LE RÉSULTAT
        </button>
    </form>

    <p class="small">
        Seuls les résultats réellement observés doivent être enregistrés.
    </p>
</div>

<div class="card">
    <h2>STATISTIQUES HISTORIQUES</h2>

    <div class="stats-grid">
        <div class="stat">
            <div class="stat-label">Résultats enregistrés</div>
            <div class="stat-value">{{ total }}</div>
        </div>

        <div class="stat">
            <div class="stat-label">Moyenne historique</div>
            <div class="stat-value">
                {% if stats %}
                    {{ "%.2f"|format(stats.mean) }}x
                {% else %}
                    —
                {% endif %}
            </div>
        </div>

        <div class="stat">
            <div class="stat-label">Minimum</div>
            <div class="stat-value">
                {% if stats %}
                    {{ "%.2f"|format(stats.min) }}x
                {% else %}
                    —
                {% endif %}
            </div>
        </div>

        <div class="stat">
            <div class="stat-label">Maximum</div>
            <div class="stat-value">
                {% if stats %}
                    {{ "%.2f"|format(stats.max) }}x
                {% else %}
                    —
                {% endif %}
            </div>
        </div>
    </div>
</div>

<div class="card">
    <h2>RÉPARTITION HISTORIQUE</h2>

    {% if stats %}
        <div class="line">
            Moins de 2x : {{ "%.1f"|format(stats.low_pct) }}%
        </div>
        <div class="bar">
            <div class="bar-fill"
                 style="width:{{ stats.low_pct }}%"></div>
        </div>

        <div class="line">
            De 2x à moins de 5x :
            {{ "%.1f"|format(stats.mid_pct) }}%
        </div>
        <div class="bar">
            <div class="bar-fill"
                 style="width:{{ stats.mid_pct }}%"></div>
        </div>

        <div class="line">
            5x et plus : {{ "%.1f"|format(stats.high_pct) }}%
        </div>
        <div class="bar">
            <div class="bar-fill"
                 style="width:{{ stats.high_pct }}%"></div>
        </div>

        <p class="small">
            Volume analysé : {{ stats.n }} résultats.
            Ces proportions décrivent uniquement l'historique.
        </p>
    {% else %}
        <p class="small">En attente de données.</p>
    {% endif %}
</div>

<div class="card">
    <h2>DERNIERS RÉSULTATS ENREGISTRÉS</h2>

    {% if results %}
        {% for r in results %}
            <div class="history-item">
                <span class="history-value">
                    {{ "%.2f"|format(r["multiplier"]) }}x
                </span>
                <span>{{ r["created_at"] }}</span>
                <span>{{ r["source"] }}</span>
            </div>
        {% endfor %}
    {% else %}
        <p class="small">
            Aucun résultat enregistré pour le moment.
        </p>
    {% endif %}
</div>

<footer>
    JETX PREDICTOR PRO • 1WIN Côte d'Ivoire<br>
    Source : saisie manuelle. Aucun collecteur automatique n'est connecté.
    Les jeux Crash sont aléatoires. Les statistiques historiques ne garantissent
    aucun résultat futur.
</footer>

</div>

<script>
function updateClock() {
    const now = new Date();

    document.getElementById("clock").textContent =
        now.toLocaleTimeString("fr-FR", {
            timeZone: "Africa/Abidjan",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit"
        });
}

updateClock();
setInterval(updateClock, 1000);
</script>

</body>
</html>
"""


# ==========================================
# PAGE PRINCIPALE
# ==========================================

@app.route("/", methods=["GET"])
def index():
    results = get_results(30)
    all_rows = get_results()

    values = [
        float(r["multiplier"])
        for r in all_rows
    ]

    sample = values[:100]
    stats = stats_for(sample)

    prediction = median(sample) if sample else None
    total = len(values)

    return render_template_string(
        TEMPLATE,
        results=results,
        stats=stats,
        prediction=prediction,
        sample_n=len(sample),
        total=total
    )


# ==========================================
# ENREGISTREMENT D'UN MULTIPLICATEUR
# ==========================================

@app.route("/add", methods=["POST"])
def add_result():
    raw = request.form.get(
        "multiplier", ""
    ).replace(",", ".").strip()

    try:
        value = float(raw)

        if value <= 0 or value > 100000:
            raise ValueError()

    except ValueError:
        flash("Veuillez saisir un multiplicateur positif valide.")
        return redirect(url_for("index"))

    timestamp = now_local().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    with db() as con:
        con.execute(
            """
            INSERT INTO results
            (multiplier, created_at, source)
            VALUES (?, ?, ?)
            """,
            (value, timestamp, "Saisie manuelle")
        )

    flash(f"Résultat {value:.2f}x enregistré.")
    return redirect(url_for("index"))


# ==========================================
# ETAT DE L'APPLICATION
# ==========================================

@app.route("/api/status")
def status():
    rows = get_results()

    return jsonify({
        "application": "JETX PREDICTOR PRO",
        "version": "2.1",
        "status": "OK",
        "plateforme": "1WIN Côte d'Ivoire",
        "jeu": "JetX",
        "resultats_enregistres": len(rows),
        "source_donnees": "Saisie manuelle",
        "collecteur_automatique": False,
        "robot_animation": "Vol horizontal, vertical et incliné",
        "timezone": "Africa/Abidjan"
    })


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# ==========================================
# DEMARRAGE
# ==========================================

init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        debug=False
    )
    
