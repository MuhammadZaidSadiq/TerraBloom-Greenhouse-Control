import os, sqlite3, time
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")
USE_SQLITE = os.getenv("USE_SQLITE", "0") == "1"
SQLITE_PATH = os.getenv("SQLITE_PATH", os.path.join(BASE_DIR, "terrabloom-local.db"))

SEED = [
    ("Tomato Bay A", "Tomatoes", "North Wing", "Ayesha", 68, 24.5, "Healthy", "High"),
    ("Herb Wall", "Basil and mint", "East Wing", "Bilal", 54, 22.0, "Needs Water", "Medium"),
    ("Orchid Room", "Orchids", "Glass House", "Sara", 76, 26.2, "Healthy", "High"),
    ("Seedling Bench", "Pepper seedlings", "South Wing", "Omar", 41, 21.4, "Critical", "Critical"),
]

def mysql_conn():
    import pymysql
    return pymysql.connect(
        host=os.getenv("DB_HOST", "db"), user=os.getenv("DB_USER", "terrabloom"),
        password=os.getenv("DB_PASSWORD", ""), database=os.getenv("DB_NAME", "terrabloom"),
        cursorclass=pymysql.cursors.DictCursor, autocommit=True, connect_timeout=5,
    )

def connect():
    if USE_SQLITE:
        conn = sqlite3.connect(SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        return conn
    return mysql_conn()

def execute(sql, params=(), fetch=False):
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute(sql.replace("%s", "?") if USE_SQLITE else sql, params)
        rows = cur.fetchall() if fetch else []
        last_id = cur.lastrowid
        if USE_SQLITE:
            conn.commit()
        return [dict(r) for r in rows], last_id
    finally:
        conn.close()

def init_db():
    for attempt in range(30):
        try:
            if USE_SQLITE:
                execute("""CREATE TABLE IF NOT EXISTS zones (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, crop TEXT NOT NULL,
                    location TEXT NOT NULL, grower TEXT NOT NULL, moisture INTEGER NOT NULL,
                    temperature REAL NOT NULL, status TEXT NOT NULL, priority TEXT NOT NULL)""")
            else:
                execute("""CREATE TABLE IF NOT EXISTS zones (
                    id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(120) NOT NULL, crop VARCHAR(120) NOT NULL,
                    location VARCHAR(120) NOT NULL, grower VARCHAR(120) NOT NULL, moisture INT NOT NULL,
                    temperature DECIMAL(5,1) NOT NULL, status VARCHAR(40) NOT NULL, priority VARCHAR(40) NOT NULL)""")
            # Two Gunicorn workers can start together. Remove any seed duplicates
            # from an earlier race, then enforce one row per zone name.
            if USE_SQLITE:
                execute("DELETE FROM zones WHERE id NOT IN (SELECT MIN(id) FROM zones GROUP BY name)")
                execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_zones_name ON zones(name)")
            else:
                execute("""DELETE z1 FROM zones z1
                           JOIN zones z2 ON z1.name = z2.name AND z1.id > z2.id""")
                indexes, _ = execute(
                    "SELECT INDEX_NAME FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='zones' AND INDEX_NAME='uq_zones_name'",
                    fetch=True)
                if not indexes:
                    execute("CREATE UNIQUE INDEX uq_zones_name ON zones(name)")
            rows, _ = execute("SELECT COUNT(*) AS total FROM zones", fetch=True)
            if rows[0]["total"] == 0:
                verb = "INSERT OR IGNORE" if USE_SQLITE else "INSERT IGNORE"
                for item in SEED:
                    execute(f"{verb} INTO zones (name,crop,location,grower,moisture,temperature,status,priority) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)", item)
            return
        except Exception:
            if attempt == 29:
                raise
            time.sleep(2)

def decorate(zone):
    zone = dict(zone)
    zone["temperature"] = float(zone["temperature"])
    moisture = int(zone["moisture"])
    zone["water_need"] = "Urgent" if moisture < 45 else "Soon" if moisture < 60 else "Good"
    zone["health_score"] = max(0, min(100, moisture + (10 if zone["status"] == "Healthy" else -10)))
    return zone

@app.get("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")

@app.get("/<path:path>")
def static_files(path):
    if path.startswith("api/"):
        return jsonify(error="Not found"), 404
    return send_from_directory(FRONTEND_DIR, path)

@app.get("/api/health")
def health():
    try:
        execute("SELECT 1", fetch=True)
        return jsonify(status="healthy", database="connected", service="terrabloom-backend")
    except Exception as exc:
        return jsonify(status="unhealthy", database="disconnected", error=str(exc)), 503

@app.get("/api/zones")
def list_zones():
    rows, _ = execute("SELECT * FROM zones ORDER BY id DESC", fetch=True)
    return jsonify(zones=[decorate(r) for r in rows])

@app.post("/api/zones")
def create_zone():
    data = request.get_json(force=True)
    required = ["name", "crop", "location", "grower"]
    if any(not str(data.get(k, "")).strip() for k in required):
        return jsonify(error="Name, crop, location and grower are required"), 400
    moisture = max(0, min(100, int(data.get("moisture", 55))))
    status = "Critical" if moisture < 45 else "Needs Water" if moisture < 60 else "Healthy"
    _, zone_id = execute(
        "INSERT INTO zones (name,crop,location,grower,moisture,temperature,status,priority) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
        (data["name"].strip(), data["crop"].strip(), data["location"].strip(), data["grower"].strip(),
         moisture, float(data.get("temperature", 23.5)), status, data.get("priority", "Medium")))
    rows, _ = execute("SELECT * FROM zones WHERE id=%s", (zone_id,), fetch=True)
    return jsonify(zone=decorate(rows[0])), 201

@app.patch("/api/zones/<int:zone_id>")
def water_zone(zone_id):
    rows, _ = execute("SELECT * FROM zones WHERE id=%s", (zone_id,), fetch=True)
    if not rows:
        return jsonify(error="Zone not found"), 404
    moisture = min(100, int(rows[0]["moisture"]) + 15)
    status = "Critical" if moisture < 45 else "Needs Water" if moisture < 60 else "Healthy"
    execute("UPDATE zones SET moisture=%s,status=%s WHERE id=%s", (moisture, status, zone_id))
    rows, _ = execute("SELECT * FROM zones WHERE id=%s", (zone_id,), fetch=True)
    return jsonify(zone=decorate(rows[0]))

@app.delete("/api/zones/<int:zone_id>")
def delete_zone(zone_id):
    execute("DELETE FROM zones WHERE id=%s", (zone_id,))
    return jsonify(deleted=True)

@app.get("/api/stats")
def stats():
    rows, _ = execute("SELECT * FROM zones", fetch=True)
    total = len(rows)
    return jsonify(
        total=total,
        healthy=sum(r["status"] == "Healthy" for r in rows),
        needs_water=sum(r["status"] == "Needs Water" for r in rows),
        critical=sum(r["status"] == "Critical" for r in rows),
        average_moisture=round(sum(int(r["moisture"]) for r in rows) / total) if total else 0,
    )

@app.get("/metrics")
def metrics():
    rows, _ = execute("SELECT status,COUNT(*) AS total FROM zones GROUP BY status", fetch=True)
    lines = ["# HELP terrabloom_app_up Whether TerraBloom is up", "# TYPE terrabloom_app_up gauge", "terrabloom_app_up 1",
             "# HELP terrabloom_zones_total Greenhouse zones by status", "# TYPE terrabloom_zones_total gauge"]
    lines += [f'terrabloom_zones_total{{status="{r["status"]}"}} {r["total"]}' for r in rows]
    return "\n".join(lines) + "\n", 200, {"Content-Type": "text/plain; version=0.0.4"}

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
