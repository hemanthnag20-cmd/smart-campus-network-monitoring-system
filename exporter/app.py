import os
import random
import smtplib
import sqlite3
import time
from datetime import datetime
from email.message import EmailMessage

from prometheus_client import Gauge, start_http_server

DB_PATH = "/data/campus_nms.db"
MAILHOG_HOST = "mailhog"
MAILHOG_PORT = 1025

DEVICE_NAMES = [
    "library-switch",
    "admin-router",
    "engineering-lab-server",
    "hostel-gateway",
]

device_up = Gauge("campus_device_up", "Whether a campus device is reachable", ["device"])
device_cpu = Gauge("campus_device_cpu_percent", "Simulated campus device CPU usage", ["device"])
device_memory = Gauge("campus_device_memory_percent", "Simulated campus device memory usage", ["device"])
device_traffic = Gauge("campus_device_traffic_mbps", "Simulated network traffic for campus devices", ["device"])


def init_db() -> None:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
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
    conn.close()


def store_metric(device: str, is_up: bool, cpu: float, memory: float, traffic: float) -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO device_metrics (device, timestamp, status, cpu, memory, traffic) VALUES (?, ?, ?, ?, ?, ?)",
        (device, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), 1 if is_up else 0, cpu, memory, traffic),
    )
    conn.commit()
    conn.close()


def store_alert(device: str, severity: str, message: str) -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO alerts (device, timestamp, severity, message) VALUES (?, ?, ?, ?)",
        (device, datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"), severity, message),
    )
    conn.commit()
    conn.close()


def send_email_alert(device: str, message: str) -> None:
    try:
        smtp_server = smtplib.SMTP(MAILHOG_HOST, MAILHOG_PORT, timeout=5)
        email = EmailMessage()
        email["Subject"] = f"Campus NMS Alert: {device}"
        email["From"] = "campus-nms@college.local"
        email["To"] = "admin@campus.local"
        email.set_content(message)
        smtp_server.send_message(email)
        smtp_server.quit()
    except Exception as exc:
        print(f"Could not send alert email for {device}: {exc}", flush=True)


def update_metrics() -> None:
    """Generate realistic health values for devices in a campus network."""
    for device in DEVICE_NAMES:
        is_up = random.random() > 0.04
        cpu = random.uniform(25, 95) if is_up else 0
        memory = random.uniform(35, 88) if is_up else 0
        traffic = random.uniform(20, 850) if is_up else 0

        device_up.labels(device).set(1 if is_up else 0)
        device_cpu.labels(device).set(cpu)
        device_memory.labels(device).set(memory)
        device_traffic.labels(device).set(traffic)

        store_metric(device, is_up, cpu, memory, traffic)

        if not is_up:
            alert_msg = f"{device} is unreachable. Immediate investigation required."
            store_alert(device, "critical", alert_msg)
            send_email_alert(device, alert_msg)
        elif cpu > 85:
            alert_msg = f"{device} is overloaded with high CPU usage ({cpu:.1f}%)."
            store_alert(device, "warning", alert_msg)
            send_email_alert(device, alert_msg)


if __name__ == "__main__":
    init_db()
    start_http_server(9101)
    while True:
        update_metrics()
        time.sleep(15)
