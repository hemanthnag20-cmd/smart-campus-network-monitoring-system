import csv
import io
import os
import secrets
import sqlite3
from datetime import datetime

from flask import Flask, jsonify, render_template_string, request, session

from inventory import DEVICE_CATALOG
from roles import ROLES, USERS

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32)

DB_PATH = "/data/campus_nms.db"

LOGIN_HTML = """
<!doctype html>
<html>
<head>
  <title>Campus NMS Login</title>
  <style>
    body { font-family: Arial, sans-serif; background: #0f172a; color: white; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }
    .card { background: #111827; padding: 30px; border-radius: 12px; width: 360px; box-shadow: 0 10px 30px rgba(0,0,0,0.4); }
    h2 { text-align: center; margin-bottom: 20px; }
    input { width: 100%; padding: 12px; margin: 8px 0; border-radius: 8px; border: 1px solid #374151; background: #1f2937; color: white; }
    button { width: 100%; padding: 12px; border: none; border-radius: 8px; background: #2563eb; color: white; font-weight: bold; cursor: pointer; }
    .error { color: #fca5a5; margin-top: 10px; }
    .roles { font-size: 12px; color: #cbd5e1; margin-top: 12px; }
  </style>
</head>
<body>
  <div class="card">
    <h2>Campus NMS Admin</h2>
    <form method="POST" action="/login">
      <input type="text" name="username" placeholder="Username" required>
      <input type="password" name="password" placeholder="Password" required>
      <button type="submit">Login</button>
    </form>
    <div class="roles">
      Demo users: admin/admin123, operator/operator123, guest/guest123
    </div>
  </div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!doctype html>
<html>
<head>
  <title>Campus NMS Dashboard</title>
  <style>
    body { font-family: Arial, sans-serif; background: #020817; color: white; margin: 0; padding: 30px; }
    h1 { margin-bottom: 20px; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 20px; margin-bottom: 20px; }
    .card { background: #111827; border-radius: 12px; padding: 20px; box-shadow: 0 10px 30px rgba(0,0,0,0.25); }
    table { width: 100%; border-collapse: collapse; margin-top: 20px; }
    th, td { border-bottom: 1px solid #334155; padding: 12px; text-align: left; }
    th { color: #93c5fd; }
    .logout { margin-top: 20px; }
    a { color: #93c5fd; text-decoration: none; }
    .topbar { display: flex; justify-content: space-between; align-items: center; }
  </style>
</head>
<body>
  <div class="topbar">
    <h1>Campus Network Monitoring Dashboard</h1>
    <div><strong>Role:</strong> {{ role }}</div>
  </div>
  <div class="grid">
    <div class="card"><strong>Online Devices</strong><div id="onlineCount">Loading...</div></div>
    <div class="card"><strong>Critical Alerts</strong><div id="alertCount">Loading...</div></div>
    <div class="card"><strong>Average CPU</strong><div id="avgCpu">Loading...</div></div>
  </div>

  <div class="card">
    <h3>Device Inventory</h3>
    <table>
      <thead>
        <tr>
          <th>ID</th>
          <th>Name</th>
          <th>Type</th>
          <th>Location</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody id="inventoryTable"></tbody>
    </table>
  </div>

  <div class="card">
    <h3>Recent Alerts</h3>
    <table>
      <thead>
        <tr>
          <th>Time</th>
          <th>Device</th>
          <th>Severity</th>
          <th>Message</th>
        </tr>
      </thead>
      <tbody id="alertTable"></tbody>
    </table>
  </div>

  <div class="logout">
    <a href="/logout">Logout</a>
    {% if role in ['admin', 'operator'] %}
    <a href="/export-report" style="margin-left:20px;">Export Report</a>
    {% endif %}
  </div>

  <script>
    async function loadData() {
      const reports = await fetch('/reports');
      const reportData = await reports.json();
      document.getElementById('onlineCount').innerText = reportData.online_devices;
      document.getElementById('alertCount').innerText = reportData.alert_count;
      document.getElementById('avgCpu').innerText = reportData.avg_cpu + '%';

      const inventory = await fetch('/inventory');
      const inventoryData = await inventory.json();
      const inventoryRows = inventoryData.devices.map(item => `
        <tr>
          <td>${item.id}</td>
          <td>${item.name}</td>
          <td>${item.type}</td>
          <td>${item.location}</td>
          <td>${item.status}</td>
        </tr>
      `).join('');
      document.getElementById('inventoryTable').innerHTML = inventoryRows;

      const alerts = await fetch('/alerts');
      const alertsData = await alerts.json();
      const rows = alertsData.alerts.map(item => `
        <tr>
          <td>${item.timestamp}</td>
          <td>${item.device}</td>
          <td>${item.severity}</td>
          <td>${item.message}</td>
        </tr>
      `).join('');
      document.getElementById('alertTable').innerHTML = rows;
    }
    loadData();
  </script>
</body>
</html>
"""


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS device_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                status INTEGER NOT NULL,
                cpu REAL NOT NULL,
                memory REAL NOT NULL,
                traffic REAL NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                severity TEXT NOT NULL,
                message TEXT NOT NULL
            )
            """
        )


@app.route("/")
def index():
    if not session.get("logged_in"):
        return render_template_string(LOGIN_HTML)
    role = session.get("role", "guest")
    if not ROLES.get(role, {}).get("can_view_dashboard"):
        return "Access denied", 403
    return render_template_string(DASHBOARD_HTML, role=role)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template_string(LOGIN_HTML)

    username = request.form.get("username")
    password = request.form.get("password")

    user = USERS.get(username)
    if user and user["password"] == password:
        session["logged_in"] = True
        session["role"] = user["role"]
        return "<script>window.location.href='/'</script>"

    return render_template_string(LOGIN_HTML + "<div class='error'>Invalid username or password.</div>")


@app.route("/logout")
def logout():
    session.pop("logged_in", None)
    session.pop("role", None)
    return "<script>window.location.href='/'</script>"


@app.route("/health")
def health():
    try:
        with get_db_connection() as conn:
            conn.execute("SELECT 1").fetchone()
        return jsonify({"status": "ok", "database": "ok"})
    except sqlite3.Error as exc:
        return jsonify({"status": "degraded", "database": "error", "detail": str(exc)}), 503


@app.route("/inventory")
def inventory():
    if not session.get("logged_in"):
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"devices": DEVICE_CATALOG})


@app.route("/alerts")
def alerts():
    if not session.get("logged_in"):
        return jsonify({"error": "Unauthorized"}), 401
    role = session.get("role", "guest")
    if not ROLES.get(role, {}).get("can_view_reports"):
        return jsonify({"error": "Forbidden"}), 403

    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT device, timestamp, severity, message FROM alerts ORDER BY id DESC LIMIT 20"
        ).fetchall()

    return jsonify({"alerts": [dict(row) for row in rows]})


@app.route("/reports")
def reports():
    if not session.get("logged_in"):
        return jsonify({"error": "Unauthorized"}), 401
    role = session.get("role", "guest")
    if not ROLES.get(role, {}).get("can_view_reports"):
        return jsonify({"error": "Forbidden"}), 403

    with get_db_connection() as conn:
        online_devices = conn.execute(
            "SELECT COUNT(DISTINCT device) FROM device_metrics WHERE status = 1"
        ).fetchone()[0]
        alert_count = conn.execute("SELECT COUNT(*) FROM alerts").fetchone()[0]
        avg_cpu = conn.execute(
            "SELECT AVG(cpu) FROM device_metrics WHERE timestamp = (SELECT MAX(timestamp) FROM device_metrics)"
        ).fetchone()[0]

    return jsonify(
        {
            "online_devices": online_devices or 0,
            "alert_count": alert_count or 0,
            "avg_cpu": round(avg_cpu or 0, 2),
            "generated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )


@app.route("/export-report")
def export_report():
    role = session.get("role", "guest")
    if not session.get("logged_in") or not ROLES.get(role, {}).get("can_view_reports"):
        return jsonify({"error": "Forbidden"}), 403

    with get_db_connection() as conn:
        rows = conn.execute(
            "SELECT device, timestamp, severity, message FROM alerts ORDER BY id DESC"
        ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["device", "timestamp", "severity", "message"])
    for row in rows:
        writer.writerow([row["device"], row["timestamp"], row["severity"], row["message"]])

    response = app.response_class(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=campus_alert_report.csv"
    return response


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=8000, debug=False)
