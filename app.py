import os
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo
from statistics import median, mean
from flask import Flask, request, redirect, render_template_string, jsonify

app = Flask(__name__)
DB = os.environ.get("JETX_DB_PATH", "/tmp/jetx_history.db")
TZ = ZoneInfo("Africa/Abidjan")


def connect():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            multiplier REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    return conn


def history(limit=100):
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM results ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def stats():
    values = [float(r["multiplier"]) for r in history(100)]
    n = len(values)

    if not n:
        return dict(pred=None, avg=None, med=None, low=None,
                    high=None, freq=0, confidence=0, count=0)

    return dict(
        pred=median(values),
        avg=mean(values),
        med=median(values),
        low=min(values),
        high=max(values),
        freq=100 * sum(v >= 2 for v in values) / n,
        confidence=min(n, 100),
        count=n
    )


PAGE = """
<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JETX PREDICTOR PRO</title>
<style>
*{box-sizing:border-box}
body{margin:0;padding:12px;background:#10141e;color:#fff;font-family:Arial}
main{max-width:700px;margin:auto}
header{padding:12px 4px 18px}
h1{font-size:21px;margin:0;color:#fff}
small,.muted{color:#9ba7ba;font-size:11px}
.card{background:#1c2432;border:1px solid #303b4c;border-radius:16px;padding:15px;margin-bottom:13px}
h2{font-size:12px;color:#ff6978;letter-spacing:1px;margin:0 0 12px}
.hero{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.pred{background:#321c28;border:1px solid #873344}
.number{font-size:42px;font-weight:bold;color:#fff;margin:12px 0}
.bar{height:8px;background:#10141e;border-radius:10px;overflow:hidden;margin:8px 0}
.fill{height:100%;background:linear-gradient(90deg,#ed2638,#ff9850)}
.robotbox{background:#111824;border-radius:12px;padding:10px;overflow:hidden}
.robotzone{height:125px;position:relative;overflow:hidden}
.robot{position:absolute;width:110px;height:105px;object-fit:contain;left:3%;top:8px}
.robotzone.active .robot{animation:flight 6s ease-in-out both}
@keyframes flight{
0%{left:3%;top:8px;transform:scaleX(1)}
20%{left:25%;top:0;transform:scaleX(1)}
43%{left:65%;top:-3px;transform:scaleX(1)}
50%{left:68%;top:-3px;transform:scaleX(-1)}
75%{left:35%;top:5px;transform:scaleX(-1)}
100%{left:3%;top:8px;transform:scaleX(1)}
}
button{border:0;border-radius:11px;background:#e9273b;color:white;padding:14px;font-weight:bold;width:100%;margin-top:12px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.stat{background:#202b3b;padding:12px;border-radius:12px}
.stat b{display:block;font-size:21px;margin-top:7px}
form input{width:100%;padding:12px;background:#101824;border:1px solid #465269;border-radius:9px;color:white;margin:8px 0}
.history{display:flex;justify-content:space-between;padding:10px 4px;border-bottom:1px solid #354052;font-size:12px}
.green{color:#45dca2}
.orange{color:#ff9d62}
.notice{font-size:10px;color:#9ba7ba;line-height:1.5;margin-top:10px}
@media(max-width:430px){.hero{grid-template-columns:1fr}.number{font-size:38px}}
</style>
</head>
<body>
<main>
<header>
<h1>🤖 JETX PREDICTOR PRO</h1>
<small>Analyse statistique JetX — 1WIN Côte d'Ivoire</small>
</header>

<section class="card">
<div class="hero">
<div class="card pred">
<h2>PRÉDICTION</h2>
<div class="number">
{% if s.pred is not none %}{{ "%.2f"|format(s.pred) }}x{% else %}—{% endif %}
</div>
<div class="muted">Médiane des {{ s.count }} derniers résultats.</div>
<div class="muted" style="margin-top:14px">Confiance de l'échantillon</div>
<b>{{ s.confidence }}%</b>
<div class="bar"><div class="fill" style="width:{{ s.confidence }}%"></div></div>
<div class="muted">{{ s.count }} résultat(s) sur 100</div>
</div>

<div class="robotbox">
<h2>ROBOT ANALYSTE</h2>
<div class="robotzone {% if animate %}active{% endif %}" id="robot">
<img class="robot" src="/static/mascotte.svg?v=5" alt="Robot JetX">
</div>
<div class="muted" id="robotStatus">
{% if animate %}Analyse en cours...{% else %}En attente{% endif %}
</div>
</div>
</div>

<form action="/predire" method="POST">
<button type="submit">🚀 LANCER LA PRÉDICTION</button>
</form>
</section>

<h2>INDICATEURS HISTORIQUES</h2>
<div class="grid">
<div class="stat"><small>MOYENNE</small><b>{{ "%.2f"|format(s.avg) if s.avg is not none else "—" }}{% if s.avg is not none %}x{% endif %}</b></div>
<div class="stat"><small>MÉDIANE</small><b>{{ "%.2f"|format(s.med) if s.med is not none else "—" }}{% if s.med is not none %}x{% endif %}</b></div>
<div class="stat"><small>MINIMUM</small><b>{{ "%.2f"|format(s.low) if s.low is not none else "—" }}{% if s.low is not none %}x{% endif %}</b></div>
<div class="stat"><small>MAXIMUM</small><b>{{ "%.2f"|format(s.high) if s.high is not none else "—" }}{% if s.high is not none %}x{% endif %}</b></div>
</div>

<section class="card" style="margin-top:13px">
<h2>FRÉQUENCE HISTORIQUE ≥ 2x</h2>
<b class="green">{{ "%.1f"|format(s.freq) }}%</b>
<div class="bar"><div class="fill" style="width:{{ s.freq }}%"></div></div>
</section>

<section class="card">
<h2>ENREGISTRER UN RÉSULTAT</h2>
<form action="/ajouter" method="POST">
<input name="multiplier" type="number" min="1" max="1000000" step="0.01" placeholder="Multiplicateur observé : ex. 2.45" required>
<button type="submit">ENREGISTRER</button>
</form>
</section>

<section class="card">
<h2>DERNIERS RÉSULTATS</h2>
{% for r in rows %}
<div class="history">
<span>{{ r.created_at }}</span>
<b class="{% if r.multiplier >= 2 %}green{% else %}orange{% endif %}">{{ "%.2f"|format(r.multiplier) }}x</b>
</div>
{% else %}
<div class="muted">Aucun résultat enregistré.</div>
{% endfor %}
</section>

<p class="notice">
La confiance indique uniquement la quantité de données disponibles.
La médiane et les statistiques décrivent le passé et ne garantissent
pas le prochain multiplicateur. JetX reste un jeu de hasard.
</p>
</main>

<script>
const zone=document.getElementById("robot");
const status=document.getElementById("robotStatus");
if(zone && zone.classList.contains("active")){
  zone.classList.remove("active");
  void zone.offsetWidth;
  requestAnimationFrame(()=>zone.classList.add("active"));
  setTimeout(()=>{
    zone.classList.remove("active");
    if(status) status.textContent="Analyse terminée — en attente";
  },6200);
}
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(
        PAGE, s=stats(), rows=history(15), animate=False
    )


@app.route("/predire", methods=["POST"])
def predire():
    return render_template_string(
        PAGE, s=stats(), rows=history(15), animate=True
    )


@app.route("/ajouter", methods=["POST"])
@app.route("/add", methods=["POST"])
def ajouter():
    try:
        value = float(request.form.get("multiplier", "").replace(",", "."))
        if not 1 <= value <= 1000000:
            return "Multiplicateur invalide", 400
    except (ValueError, TypeError):
        return "Valeur invalide", 400

    conn = connect()
    conn.execute(
        "INSERT INTO results (multiplier, created_at) VALUES (?, ?)",
        (value, datetime.now(TZ).strftime("%d/%m/%Y %H:%M:%S"))
    )
    conn.commit()
    conn.close()
    return redirect("/")


@app.route("/api/status")
def api_status():
    s = stats()
    return jsonify({
        "application": "JETX PREDICTOR PRO",
        "version": "5.1",
        "status": "OK",
        "jeu": "JetX",
        "plateforme": "1WIN Côte d'Ivoire",
        "source_donnees": "Saisie manuelle",
        "collecteur_connecte": False,
        "automatisation": "Non configurée",
        "resultats_enregistres": s["count"],
        "confiance_echantillon": s["confidence"]
    })


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


with app.app_context():
    conn = connect()
    conn.close()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
    
