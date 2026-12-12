# Smart Campus Network Monitoring System

A Docker-based demonstration system for monitoring simulated campus network devices. It collects device health and resource metrics, stores metric and alert history in SQLite, exposes metrics to Prometheus, and visualizes them in Grafana. A small Flask admin site provides a login-protected inventory and reports.

> **Academic/demo project:** device data is simulated. The sample credentials and Flask session configuration are for local demonstration only and must not be used in a production deployment.

## Features

- Simulated availability, CPU, memory, and traffic metrics for four campus devices
- Prometheus scraping and threshold-based alert rules
- Grafana dashboard provisioned automatically at startup
- SQLite history shared by the exporter and admin service
- Role-based admin dashboard, inventory, alert history, and CSV export
- MailHog inbox for local email-alert demonstrations

## Architecture

![Campus NMS architecture](docs/architecture.svg)

The exporter updates metrics every 15 seconds. Prometheus scrapes those metrics and evaluates alert rules; the exporter also stores readings and triggered alert events in SQLite. Grafana reads Prometheus metrics, while the admin site reads the SQLite database.

## Requirements

- Docker Desktop with Docker Compose v2
- A free local port for each service: `3000`, `8000`, `8025`, `9090`, and `9101` (SMTP uses `1025`)

## Start the project

Run these commands from the project directory:

```powershell
docker compose up --build -d
docker compose ps
```

Allow a short time for the first metrics and dashboards to appear.

| Service | URL | Demo login |
|---|---|---|
| Admin dashboard | <http://localhost:8000> | `admin` / `admin123` |
| Grafana | <http://localhost:3000> | `admin` / `admin` |
| Prometheus | <http://localhost:9090> | — |
| Exporter metrics | <http://localhost:9101/metrics> | — |
| MailHog inbox | <http://localhost:8025> | — |

The provisioned Grafana dashboard is named **Smart Campus Network Monitoring Dashboard**. Other sample admin accounts are `operator` / `operator123` and `guest` / `guest123`; the guest role is intentionally denied dashboard and report access.

## Demo walkthrough

The short demo video is in [`docs/campus-nms-demo.webm`](docs/campus-nms-demo.webm). Its recording script is [`docs/record_demo.py`](docs/record_demo.py).

To record it again, start the stack, install Playwright for Python, and run:

```powershell
py -m pip install playwright
py -m playwright install ffmpeg
py docs\record_demo.py --record
```

The script uses Microsoft Edge and writes the recording to `docs/campus-nms-demo.webm`.

## Useful commands

```powershell
# Follow service logs
docker compose logs -f exporter admin prometheus grafana

# Stop services (keeps named volumes and saved history)
docker compose down

# Stop services and delete persisted database/dashboard data
docker compose down -v
```

## Project layout

```text
admin_service/       Flask admin dashboard, roles, and device catalog
exporter/            Simulated metrics exporter and SQLite event writer
prometheus/           Scrape configuration and alert rules
grafana/              Provisioned data source and dashboard
docs/                 Architecture illustration and project report
docker-compose.yml    Local multi-service stack
```

See [`docs/PROJECT_REPORT.md`](docs/PROJECT_REPORT.md) for the project report, implementation details, verification notes, and limitations.

## Notes and limitations

- The exporter generates random values; it does not poll physical switches, routers, servers, or SNMP agents.
- Metric and alert history is stored in the `nms-db` Docker volume. It is shared by the exporter and admin service.
- Email is routed to the local MailHog test inbox; it is not delivered to real mailboxes.
- Demo users are defined in source. The Flask session key is randomly generated at startup unless `FLASK_SECRET_KEY` is set in the environment; set a strong, private value when deploying multiple instances. Replace the demo accounts with hashed passwords and proper identity management before exposing the app beyond a trusted local network.
- The guest role cannot view reports, although the dashboard currently presents the same report widgets to users who are allowed into it; use admin/operator accounts for the complete demo.

## License

No license has been assigned. Contact the project owner before reusing or redistributing this project.
