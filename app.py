
import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
from statistics import mean, median

from flask import Flask, request, redirect, url_for, render_template_string, jsonify

app = Flask(__name__)

APP_NAME = "JETX PREDICTOR PRO"
PLATEFORME = "1WIN Côte d'Ivoire"
JEU = "JetX"
TZ = ZoneInfo("Africa/Abidjan")
DB_PATH = os.environ.get("JETX_DB_PATH", "/tmp/jetx_history.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            multiplier REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    return conn


def get_results():
    conn = get_db()
    rows = conn.execute(
        "SELECT multiplier, created_at FROM results ORDER BY id DESC LIMIT 100"
    ).fetchall()
    conn.close()
    return rows


def get_stats(values):
    if not values:
        return {
            "total": 0, "average": None, "median": None,
            "minimum": None, "maximum": None,
            "under2": 0, "between2and5": 0, "over5": 0
        }

    total = len(values)
    return {
        "total": total,
        "average": mean(values),
        "median": median(values),
        "minimum": min(values),
        "maximum": max(values),
        "under2": sum(v < 2 for v in values) / total * 100,
        "between2and5": sum(2 <= v < 5 for v in values) / total * 100,
        "over5": sum(v >= 5 for v in values) / total * 100
    }


PAGE = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JETX PREDICTOR PRO</title>
<style>
*{box-sizing:border-box}
body{
    margin:0;padding:16px;
    background:#080d18;color:#f5f7fb;
    font-family:Arial,sans-serif;
}
.container{max-width:650px;margin:auto}
header{text-align:center;padding:15px 5px}
h1{font-size:25px;color:#ff414b;margin:5px}
.subtitle{color:#aeb9ca;font-size:13px}
.card{
    background:#121c2d;border:1px solid #29364c;
    border-radius:15px;padding:17px;margin:14px 0;
}
h2{font-size:17px;margin:0 0 12px;color:#fff}
.robot-zone{
    position:relative;height:190px;overflow:hidden;
    background:linear-gradient(180deg,#111c30,#0a1220);
    border:1px solid #29364c;border-radius:15px;
}
.robot-zone:before{
    content:"";position:absolute;left:0;right:0;top:50%;
    height:1px;background:#26354b;
}
.robot{
    position:absolute;width:145px;height:145px;
    object-fit:contain;top:18px;left:4%;
    filter:drop-shadow(0 0 10px #ff293d);
    animation:robotFlight 8s linear infinite;
    transform-origin:center;
}
@keyframes robotFlight{
    0%{left:4%;transform:translateY(5px) scaleX(1)}
    20%{transform:translateY(-10px) scaleX(1)}
    45%{left:78%;transform:translateY(-5px) scaleX(1)}
    50%{left:78%;transform:translateY(0) scaleX(-1)}
    70%{transform:translateY(-12px) scaleX(-1)}
    95%{left:4%;transform:translateY(5px) scaleX(-1)}
    100%{left:4%;transform:translateY(5px) scaleX(1)}
}
.status{text-align:center;color:#ff737b;font-size:12px;margin-top:10px}
.prediction{
    text-align:center;padding:20px 10px;
    border:1px solid #87313c;border-radius:12px;
    background:#24131d;
}
.prediction .label{color:#ff7c85;font-size:13px}
.prediction .value{font-size:34px;font-weight:bold;margin:10px 0;color:#fff}
.note{font-size:12px;color:#aeb9ca;line-height:1.5}
input{
    width:100%;padding:14px;border-radius:9px;
    border:1px solid #45536a;background:#091221;
    color:white;font-size:17px;margin:9px 0;
}
button{
    width:100%;padding:14px;border:0;border-radius:9px;
    background:#e52f40;color:white;font-size:15px;
    font-weight:bold;cursor:pointer;
}
button:active{opacity:.8}
.grid{
    display:grid;grid-template-columns:repeat(2,1fr);
    gap:10px;
}
.stat{
    background:#0b1525;padding:13px;border-radius:10px;
    border:1px solid #29364c;
}
.stat small{display:block;color:#9eacc0;font-size:11px}
.stat strong{display:block;font-size:19px;margin-top:7px}
table{width:100%;border-collapse:collapse;font-size:13px}
td,th{padding:10px 5px;border-bottom:1px solid #29364c;text-align:left}
th{color:#aeb9ca}
footer{text-align:center;color:#8996aa;font-size:11px;padding:18px}
@media(max-width:380px){
    .robot{width:125px;height:125px}
    .grid{gap:7px}
}
</style>
</head>
<body>
<div class="container">
<header>
<h1>🤖 JETX PREDICTOR PRO</h1>
<div class="subtitle">Analyse statistique JetX — 1WIN Côte d'Ivoire</div>
</header>

<section class="card">
<h2>ROBOT EN ANALYSE</h2>
<div class="robot-zone">
<img class="robot" src="/static/mascotte.svg" alt="Robot JetX en vol">
</div>
<div class="status">PROPULSEURS ACTIVÉS — VOL HORIZONTAL</div>
</section>

<section class="card">
<h2>PRÉDICTION STATISTIQUE</h2>
<div class="prediction">
<div class="label">MÉDIANE HISTORIQUE</div>
<div class="value">
{% if stats.median is not none %}
{{ "%.2f"|format(stats.median) }}x
{% else %}
En attente
{% endif %}
</div>
<div class="note">
Médiane des résultats enregistrés. Cette valeur décrit l'historique
et ne prédit pas le prochain tour.
</div>
</div>
</section>

<section class="card">
<h2>ENREGISTRER UN RÉSULTAT</h2>
<form method="POST" action="/ajouter">
<input type="number" name="multiplier" min="0.01"
       max="100000" step="0.01" placeholder="Exemple : 2.45"
       required>
<button type="submit">ENREGISTRER LE RÉSULTAT</button>
</form>
</section>

<section class="card">
<h2>STATISTIQUES HISTORIQUES</h2>
<div class="grid">
<div class="stat"><small>Résultats enregistrés</small><strong>{{ stats.total }}</strong></div>
<div class="stat"><small>Moyenne historique</small><strong>{{ "%.2f"|format(stats.average) if stats.average is not none else "—" }}</strong></div>
<div class="stat"><small>Minimum</small><strong>{{ "%.2f"|format(stats.minimum) if stats.minimum is not none else "—" }}</strong></div>
<div class="stat"><small>Maximum</small><strong>{{ "%.2f"|format(stats.maximum) if stats.maximum is not none else "—" }}</strong></div>
<div class="stat"><small>Fréquence inférieure à 2x</small><strong>{{ "%.1f"|format(stats.under2) }}%</strong></div>
<div class="stat"><small>Fréquence de 2x à 5x</small><strong>{{ "%.1f"|format(stats.between2and5) }}%</strong></div>
<div class="stat"><small>Fréquence supérieure ou égale à 5x</small><strong>{{ "%.1f"|format(stats.over5) }}%</strong></div>
</div>
</section>

<section class="card">
<h2>HISTORIQUE DES RÉSULTATS</h2>
{% if results %}
<table>
<thead><tr><th>Multiplicateur</th><th>Date et heure</th></tr></thead>
<tbody>
{% for item in results %}
<tr>
<td>{{ "%.2f"|format(item.multiplier) }}x</td>
<td>{{ item.created_at }}</td>
</tr>
{% endfor %}
</tbody>
</table>
{% else %}
<p class="note">Aucun résultat enregistré pour le moment.</p>
{% endif %}
</section>

<footer>
Serveur connecté · Source : saisie manuelle<br>
Les statistiques ne garantissent pas le résultat du prochain tour.
</footer>
</div>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():
    rows = get_results()
    values = [float(row["multiplier"]) for row in rows]
    stats = get_stats(values)
    return render_template_string(PAGE, stats=stats, results=rows)


@app.route("/ajouter", methods=["POST"])
@app.route("/add", methods=["POST"])
def ajouter():
    raw = request.form.get("multiplier", "").replace(",", ".")
    try:
        value = float(raw)
        if value <= 0 or value > 100000:
            return "Multiplicateur invalide. Retournez au tableau de bord.", 400
    except (ValueError, TypeError):
        return "Valeur invalide. Retournez au tableau de bord.", 400

    conn = get_db()
    conn.execute(
        "INSERT INTO results (multiplier, created_at) VALUES (?, ?)",
        (value, datetime.now(TZ).strftime("%d/%m/%Y %H:%M:%S"))
    )
    conn.commit()
    conn.close()
    return redirect(url_for("index"))


@app.route("/api/status")
def api_status():
    rows = get_results()
    return jsonify({
        "application": APP_NAME,
        "version": "3.0",
        "status": "OK",
        "plateforme": PLATEFORME,
        "jeu": JEU,
        "source_donnees": "Saisie manuelle",
        "collecteur_connecte": False,
        "resultats_enregistres": len(rows),
        "robot_animation": "Vol horizontal avec demi-tour et retour"
    })


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
    
