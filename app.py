import os
import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from statistics import median, mean

from flask import Flask, jsonify, render_template_string, request

APP_NAME = "LUCKY JET PREDICTOR PRO"
GAME_NAME = "Lucky Jet"
PLATFORM_NAME = "1WIN Côte d'Ivoire"
TIMEZONE_NAME = "Africa/Abidjan"
TZ = ZoneInfo(TIMEZONE_NAME)

# Keep the same database path as the previous app so the old file is not discarded.
# Legacy rows are labelled JetX during migration and are never used for Lucky Jet.
DB_PATH = os.environ.get("JETX_DB_PATH", "jetx_history.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")


def now_local():
    return datetime.now(TZ)


def db():
    conn = sqlite3.connect(DB_PATH, timeout=20)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                multiplier REAL NOT NULL CHECK(multiplier > 0),
                created_at TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'Historique importé',
                game TEXT NOT NULL DEFAULT 'JetX',
                platform TEXT NOT NULL DEFAULT '1WIN'
            )
        """)

        # Upgrade the older database without deleting its existing rows.
        columns = {
            row["name"]
            for row in con.execute("PRAGMA table_info(results)").fetchall()
        }
        if "game" not in columns:
            con.execute(
                "ALTER TABLE results ADD COLUMN game TEXT NOT NULL DEFAULT 'JetX'"
            )
        if "platform" not in columns:
            con.execute(
                "ALTER TABLE results ADD COLUMN platform TEXT NOT NULL DEFAULT '1WIN'"
            )
        if "source" not in columns:
            con.execute(
                "ALTER TABLE results ADD COLUMN source TEXT NOT NULL DEFAULT 'Historique importé'"
            )


def get_luckyjet_results(limit=100):
    with db() as con:
        rows = con.execute(
            """
            SELECT id, multiplier, created_at, source
            FROM results
            WHERE game = ? AND platform = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (GAME_NAME, "1WIN", limit),
        ).fetchall()
    return list(rows)


def summarize(rows):
    values = [float(row["multiplier"]) for row in rows]
    if not values:
        return None

    n = len(values)
    return {
        "count": n,
        "mean": round(mean(values), 2),
        "median": round(median(values), 2),
        "minimum": round(min(values), 2),
        "maximum": round(max(values), 2),
        "below_2": round(sum(v < 2 for v in values) * 100 / n, 1),
        "from_2_to_5": round(sum(2 <= v < 5 for v in values) * 100 / n, 1),
        "at_least_5": round(sum(v >= 5 for v in values) * 100 / n, 1),
    }


PAGE = r"""
<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#111827">
<title>LUCKY JET PREDICTOR PRO</title>
<style>
:root{color-scheme:dark;--bg:#090d18;--panel:#141c2d;--line:#29364d;--red:#f04452;--white:#f7f8fb;--muted:#aab5c7;--green:#37d69a}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(circle at top,#1b2940 0,#090d18 55%);color:var(--white);font-family:Arial,sans-serif}
main{max-width:760px;margin:auto;padding:20px 14px 40px}
header{text-align:center;padding:18px 8px 20px}
h1{font-size:clamp(25px,6vw,38px);margin:0 0 8px;letter-spacing:1px}
.subtitle{color:var(--muted);font-size:14px}
.pill{display:inline-block;margin-top:12px;padding:7px 12px;border:1px solid var(--line);border-radius:20px;color:#ffd5d8;font-size:12px}
.card{background:linear-gradient(145deg,#182338,#111827);border:1px solid var(--line);border-radius:18px;padding:18px;margin:12px 0;box-shadow:0 12px 30px #0003}
.label{color:var(--muted);font-size:12px;text-transform:uppercase;letter-spacing:1px}
.big{font-size:clamp(36px,10vw,54px);font-weight:800;margin:10px 0;color:#fff}
.note{font-size:13px;line-height:1.5;color:var(--muted)}
button{width:100%;border:0;border-radius:13px;padding:16px;background:linear-gradient(90deg,#e52d3d,#ff5964);color:white;font-weight:800;font-size:17px;letter-spacing:.5px;margin-top:12px}
button:disabled{opacity:.6}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.stat{background:#0d1524;border:1px solid var(--line);border-radius:12px;padding:13px}
.stat strong{display:block;font-size:22px;margin-top:7px}
.status{padding:11px;border-radius:10px;background:#0d1524;border:1px solid var(--line);font-size:13px;line-height:1.5}
.warning{color:#ffd48a}
.good{color:var(--green)}
#message{min-height:42px;margin-top:12px}
.countdown{font-size:36px;font-weight:800;letter-spacing:2px;margin:8px 0;color:#ff6873}
footer{text-align:center;color:var(--muted);font-size:11px;line-height:1.5;padding:18px}
@media(max-width:420px){.grid{grid-template-columns:1fr 1fr}.card{padding:15px}}
</style>
</head>
<body>
<main>
<header>
  <h1>LUCKY JET PREDICTOR PRO</h1>
  <div class="subtitle">Analyse statistique • 1WIN Côte d’Ivoire</div>
  <div class="pill">JEU : LUCKY JET UNIQUEMENT</div>
</header>

<section class="card">
  <div class="label">PRÉDICTION / RÉFÉRENCE HISTORIQUE</div>
  <div class="big" id="reference">—</div>
  <div class="note" id="prediction-note">Appuie sur ANALYSER pour examiner les données Lucky Jet disponibles.</div>
  <button id="analyze">ANALYSER</button>
  <div id="message" class="note" role="status">Prêt. Aucune connexion aux résultats en direct n’est actuellement configurée.</div>
</section>

<section class="card">
  <div class="label">TOP DÉPART — MINUTEUR</div>
  <div class="big" id="start-time">--:--</div>
  <div class="countdown" id="countdown">--:--</div>
  <div class="note">Le minuteur est un rappel horaire réglé à partir du clic. Il ne détecte pas un moment favorable et ne prédit pas le résultat du jeu.</div>
</section>

<section class="card">
  <div class="label">ÉTAT DU COLLECTEUR</div>
  <p class="status warning" id="collector-status">Collecteur en attente : aucune source publique de résultats Lucky Jet n’est configurée. Le site 1WIN peut protéger ses données derrière son application ou une session.</p>
</section>

<section class="card">
  <div class="label">DONNÉES LUCKY JET — 1WIN</div>
  <div class="grid">
    <div class="stat"><span class="label">Résultats disponibles</span><strong id="count">0</strong></div>
    <div class="stat"><span class="label">Moyenne historique</span><strong id="average">—</strong></div>
    <div class="stat"><span class="label">Minimum</span><strong id="minimum">—</strong></div>
    <div class="stat"><span class="label">Maximum</span><strong id="maximum">—</strong></div>
  </div>
  <p class="note" id="data-note">Les anciens résultats JetX sont conservés séparément et ne sont pas utilisés ici.</p>
</section>

<footer>
  L’analyse historique ne permet pas de connaître avec certitude le prochain multiplicateur.
  Aucun résultat, horaire ou gain n’est garanti. Les jeux d’argent comportent un risque de perte.
</footer>
</main>

<script>
const analyzeButton = document.getElementById("analyze");
const message = document.getElementById("message");

async function analyze() {
  analyzeButton.disabled = true;
  message.textContent = "Analyse des données Lucky Jet enregistrées…";
  try {
    const response = await fetch("/api/analyze", {cache: "no-store"});
    const data = await response.json();
    document.getElementById("count").textContent = data.count;
    if (data.statistics) {
      const s = data.statistics;
      document.getElementById("reference").textContent = s.median.toFixed(2) + "x";
      document.getElementById("prediction-note").textContent =
        "Médiane descriptive des " + data.count +
        " résultats Lucky Jet enregistrés. Ce n’est pas une prédiction du prochain tour.";
      document.getElementById("average").textContent = s.mean.toFixed(2) + "x";
      document.getElementById("minimum").textContent = s.minimum.toFixed(2) + "x";
      document.getElementById("maximum").textContent = s.maximum.toFixed(2) + "x";
      message.textContent = "Analyse terminée. Historique Lucky Jet disponible : " + data.count + " résultat(s).";
    } else {
      document.getElementById("reference").textContent = "—";
      document.getElementById("prediction-note").textContent =
        "Aucune donnée Lucky Jet vérifiée n’est disponible. Aucune valeur fictive ne sera affichée.";
      document.getElementById("average").textContent = "—";
      document.getElementById("minimum").textContent = "—";
      document.getElementById("maximum").textContent = "—";
      message.textContent = "Analyse terminée, mais aucune donnée Lucky Jet n’est disponible pour calculer une référence.";
    }
  } catch (error) {
    message.textContent = "Impossible de joindre le serveur. Réessaie lorsque le tableau de bord est chargé.";
  } finally {
    analyzeButton.disabled = false;
  }
}

let targetTime = null;
let countdownInterval = null;
function startCountdown() {
  targetTime = Date.now() + 5 * 60 * 1000;
  const target = new Date(targetTime);
  document.getElementById("start-time").textContent =
    target.toLocaleTimeString("fr-FR", {hour:"2-digit", minute:"2-digit", timeZone:"Africa/Abidjan"});
  if (countdownInterval) clearInterval(countdownInterval);
  function tick() {
    const remaining = Math.max(0, targetTime - Date.now());
    const totalSeconds = Math.floor(remaining / 1000);
    const minutes = String(Math.floor(totalSeconds / 60)).padStart(2, "0");
    const seconds = String(totalSeconds % 60).padStart(2, "0");
    document.getElementById("countdown").textContent = minutes + ":" + seconds;
    if (remaining <= 0) {
      clearInterval(countdownInterval);
      document.getElementById("countdown").textContent = "TOP DÉPART !";
      message.textContent = "Le minuteur est arrivé à zéro. Cela ne signifie pas qu’un gain est probable.";
    }
  }
  tick();
  countdownInterval = setInterval(tick, 1000);
}

analyzeButton.addEventListener("click", () => {
  analyze();
  startCountdown();
});
</script>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(PAGE)


@app.get("/api/analyze")
def api_analyze():
    rows = get_luckyjet_results(100)
    stats = summarize(rows)
    return jsonify({
        "application": APP_NAME,
        "game": GAME_NAME,
        "platform": PLATFORM_NAME,
        "count": len(rows),
        "statistics": stats,
        "prediction_available": False,
        "live_collector_connected": False,
        "message": (
            "Statistiques historiques uniquement. Aucun flux de résultats en direct "
            "n'est configuré."
        ),
        "timezone": TIMEZONE_NAME,
    })


@app.get("/api/status")
def api_status():
    rows = get_luckyjet_results(1000000)
    return jsonify({
        "application": APP_NAME,
        "version": "2.0",
        "status": "OK",
        "platform": PLATFORM_NAME,
        "game": GAME_NAME,
        "luckyjet_results": len(rows),
        "source_data": "Aucune source en direct configurée",
        "live_collector_connected": False,
        "timezone": TIMEZONE_NAME,
    })


@app.get("/health")
def health():
    return jsonify({"status": "ok", "application": APP_NAME})


init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False,
    )
    
