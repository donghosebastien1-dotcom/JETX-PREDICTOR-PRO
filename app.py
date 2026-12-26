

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
*{box-sizing:border-box}
body{margin:0;background:#07111f;color:#eef5ff;font-family:Arial,sans-serif;padding:18px}
.container{max-width:650px;margin:auto}
header{text-align:center;padding:20px 8px}
h1{color:#38bdf8;font-size:27px;margin:5px}
.subtitle{color:#a9bad0}
.card{background:#122238;border:1px solid #29425e;border-radius:15px;padding:18px;margin:15px 0}
.big{font-size:38px;color:#38bdf8;font-weight:bold;text-align:center;margin:12px}
button{background:#0284c7;color:white;border:0;border-radius:9px;padding:13px;width:100%;font-weight:bold;font-size:16px}
input{width:100%;padding:14px;border-radius:8px;border:1px solid #45617e;background:#07111f;color:white;margin:10px 0}
.stat{display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid #29425e}
.small{font-size:12px;color:#9fb2c9;line-height:1.5}
li{padding:7px 0}
</style>
</head>
<body>
<div class="container">
<header>
<h1>🤖 JETX PREDICTOR PRO</h1>
<div class="subtitle">Analyse statistique JetX — 1WIN Côte d'Ivoire</div>
</header>

<div class="card">
<h2>PRÉDICTION STATISTIQUE</h2>
<div class="big">{{ prediction }}</div>
<p class="small">Médiane des 100 derniers multiplicateurs enregistrés. Ce chiffre décrit l'historique, il ne prédit pas le prochain tour.</p>
</div>

<div class="card">
<h2>Enregistrer un résultat</h2>
<form method="POST" action="/ajouter">
<input type="number" name="multiplier" step="0.01" min="1" placeholder="Exemple : 2.45" required>
<button type="submit">ENREGISTRER LE RÉSULTAT</button>
</form>
</div>

<div class="card">
<h2>Statistiques historiques</h2>
<div class="stat"><span>Résultats enregistrés</span><strong>{{ total }}</strong></div>
<div class="stat"><span>Moyenne historique</span><strong>{{ moyenne }}</strong></div>
<div class="stat"><span>Minimum</span><strong>{{ minimum }}</strong></div>
<div class="stat"><span>Maximum</span><strong>{{ maximum }}</strong></div>
<div class="stat"><span>Fréquence ≥ 2x</span><strong>{{ frequence }}</strong></div>
<div class="stat"><span>Qualité de l'échantillon</span><strong>{{ confiance }}</strong></div>
</div>

<div class="card">
<h2>Derniers résultats enregistrés</h2>
{% if results %}
<ol>
{% for r in results %}
<li>{{ "%.2f"|format(r["multiplier"]) }}x — {{ r["created_at"] }}</li>
{% endfor %}
</ol>
{% else %}
<p>Aucun résultat enregistré pour le moment.</p>
{% endif %}
</div>

<p class="small">Source : saisie manuelle. Aucun collecteur automatique n'est connecté. Les jeux Crash sont aléatoires : les statistiques historiques ne garantissent aucun résultat futur.</p>
</div>
</body>
</html>
"""

@app.route("/", methods=["GET"])
def accueil():
    results = get_results()
    values = [float(r["multiplier"]) for r in results]
    total = len(values)

    prediction = f"{median(values[:100]):.2f}x" if values else "En attente"
    moyenne = f"{mean(values):.2f}x" if values else "—"
    minimum = f"{min(values):.2f}x" if values else "—"
    maximum = f"{max(values):.2f}x" if values else "—"
    frequence = f"{sum(v >= 2 for v in values) / total * 100:.1f}%" if total else "—"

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
            return "Valeur invalide. Le multiplicateur doit être supérieur ou égal à 1.", 400

        maintenant = datetime.now(TZ).strftime("%d/%m/%Y %H:%M:%S")
        with get_db() as conn:
            conn.execute(
                "INSERT INTO results (multiplier, created_at) VALUES (?, ?)",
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
        "collecteur_connecte": False
    }

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
