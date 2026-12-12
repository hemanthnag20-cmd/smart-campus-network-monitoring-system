# Smart Campus Network Monitoring System — Project Report

## Abstract

The Smart Campus Network Monitoring System is a containerized academic demonstration of a small network operations stack. A Python exporter simulates health and resource measurements for campus devices, records readings and alert events in SQLite, and exposes Prometheus metrics. Prometheus scrapes those metrics and evaluates alert rules. Grafana presents the time series, a Flask admin service provides a role-based view of inventory and reports, and MailHog captures test email notifications.

## Problem statement

Campus networks depend on switches, routers, servers, and gateways. When a device becomes unavailable or overloaded, administrators need a straightforward way to see its condition and review recent events. This project demonstrates how monitoring, alerting, historical records, and a dashboard can be combined in a local, reproducible environment.

## Objectives

1. Expose live device availability, CPU, memory, and traffic measurements.
2. Collect metrics centrally and evaluate threshold-based alert rules.
3. Keep a local history of readings and generated alerts.
4. Present network status through Grafana and an admin-facing web page.
5. Demonstrate a test email workflow without sending real email.

## Scope

This implementation simulates four devices: a library switch, administration router, engineering lab server, and hostel gateway. Values are generated every 15 seconds. It is a demonstration, not a production network management solution: it does not communicate with physical devices or implement SNMP polling.

## Architecture and data flow

![System architecture](architecture.svg)

1. The Python exporter generates a status and synthetic CPU, memory, and traffic values for each device.
2. The exporter updates Prometheus gauges at `:9101/metrics` and writes each reading to the shared SQLite database.
3. When a device is simulated as unreachable or CPU exceeds the warning threshold, the exporter records an alert and attempts to send a message to MailHog.
4. Prometheus scrapes the exporter and evaluates rules in `prometheus/alerts.yml`.
5. Grafana reads Prometheus and loads its data source and dashboard from the provisioning files.
6. The Flask admin service reads the shared SQLite tables for the inventory/report view and CSV alert export.

## Technology stack

| Component | Purpose |
|---|---|
| Python and Flask | Metrics exporter and admin web service |
| SQLite | Local device metric and alert history |
| Prometheus | Metric scraping, query API, and alert rule evaluation |
| Grafana | Provisioned metrics dashboard |
| MailHog | Local SMTP sink and browser inbox for test alerts |
| Docker Compose | Repeatable local service deployment |

## Main functions

- **Metrics:** `campus_device_up`, `campus_device_cpu_percent`, `campus_device_memory_percent`, and `campus_device_traffic_mbps`, labeled by device.
- **Alerts:** Prometheus rules flag down devices and high CPU. The exporter also logs events in SQLite and sends SMTP test messages for those conditions.
- **Admin site:** Provides login, inventory, summary reports, recent alert history, and CSV export for permitted roles.
- **Dashboard:** Shows availability, per-device CPU and memory, network traffic, and device status in Grafana.
- **Persistent data:** The Compose `nms-db` volume is mounted by both the exporter and admin service.

## Run and operate

Requirements: Docker Desktop and Docker Compose v2.

```powershell
docker compose up --build -d
docker compose ps
```

Open the following local endpoints:

| Service | Address | Demo credentials |
|---|---|---|
| Admin | <http://localhost:8000> | `admin` / `admin123` |
| Grafana | <http://localhost:3000> | `admin` / `admin` |
| Prometheus | <http://localhost:9090> | Not required |
| Exporter | <http://localhost:9101/metrics> | Not required |
| MailHog | <http://localhost:8025> | Not required |

Stop the stack with `docker compose down`. This keeps persisted volumes. To remove the database and Grafana state as well, use `docker compose down -v`.

## Verification

The project stack was built and started using Docker Compose. Verification included:

- Confirming all five containers were running.
- Querying `/health` on the admin service and confirming the shared database connection.
- Reading the exporter metrics endpoint and confirming all four device labels were exposed.
- Querying Prometheus for `campus_device_up`.
- Logging into the admin service and loading the report and inventory APIs.
- Confirming the provisioned dashboard was discoverable in Grafana.

The short browser demo is included at [`campus-nms-demo.webm`](campus-nms-demo.webm); the reproducible recording script is [`record_demo.py`](record_demo.py).

## Security and operational limitations

- Device telemetry is synthetic and random; no real switch/router/server is monitored.
- Demo passwords are stored in source code and are not hashed.
- The Flask session signing key is randomly generated at startup by default. Multi-instance deployments should set a strong, private `FLASK_SECRET_KEY` consistently across instances.
- SMTP is directed to MailHog and must not be mistaken for production email delivery.
- There is no HTTPS, external identity provider, or production secrets management.
- The guest role is denied reports and dashboard access; the dashboard requires an admin or operator account for its report widgets.
- Prometheus alert rules evaluate conditions but no Alertmanager service is configured to route Prometheus notifications. The separate exporter-side email simulation is sent to MailHog.

Do not expose this configuration to the public internet. A production version would require real device integrations, password hashing, environment-managed secrets, HTTPS, hardened authorization, backups, and Alertmanager-based notification routing.

## Future enhancements

- Integrate real devices through SNMP or supported vendor APIs.
- Add Alertmanager with configurable routes and notification receivers.
- Move user accounts and secrets into a secure configuration store.
- Add filtering, pagination, and time-range selection to reports.
- Add automated integration tests and health checks for every service.

## Conclusion

This project demonstrates a complete, locally runnable monitoring pipeline: metric generation, collection, visualization, event history, basic role-based access, and email-alert testing. Its simulated data and simplified authentication make it suitable for learning and demonstration, not production operations.
