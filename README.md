# Production Monitoring & Alerting System

**Repository:** [github.com/raja-saif/prometheus-grafana-monitoring-stack](https://github.com/raja-saif/prometheus-grafana-monitoring-stack)

A complete monitoring pipeline built with **Prometheus, Grafana, Alertmanager,
Blackbox Exporter, Node Exporter** and a sample Python application — all wired
up via Docker Compose and integrated with **Slack** for paging.

---

## 1. Architecture

```
                   +-------------------+
                   |   Sample Python   |
                   |   App (Flask)     |  /metrics  +
                   +---------+---------+            |
                             |                      |
+----------------+   scrape  |   scrape   +---------v---------+
| Node Exporter  +<----------+----------->+  Blackbox Exporter |
| (host metrics) |                        | (probes endpoints) |
+--------+-------+                        +---------+----------+
         |                                          |
         |  scrape (CPU/mem/disk)                   |  /probe
         v                                          v
   +-----+---------------------------------------------+
   |                    Prometheus                     |
   |  - scrapes all exporters                          |
   |  - evaluates alert_rules.yml + recording_rules.yml|
   +-----+---------------------------------------------+
         |  fires alerts                |  data source
         v                              v
   +-----+--------+              +------+------+
   | Alertmanager +------------->+   Grafana   |
   |  routes &    |   webhook    | dashboards  |
   |  groups      |              +-------------+
   +-----+--------+
         |
         v
     +---+---+
     | Slack |
     +-------+
```

### Components

| Service        | Port  | Purpose                                                      |
|----------------|-------|--------------------------------------------------------------|
| Prometheus     | 9090  | Metric collection, alert evaluation                          |
| Alertmanager   | 9093  | Alert routing/grouping, sends to Slack                       |
| Grafana        | 3000  | Dashboards (admin/admin)                                     |
| Node Exporter  | 9100  | Host CPU / memory / disk / network metrics                   |
| Blackbox       | 9115  | HTTP/TCP/ICMP probing of external & internal endpoints       |
| python-app     | 8000  | Sample Flask service exposing custom Prometheus metrics      |

All services share the `monitor-net` Docker bridge network so they can talk to
each other by container name.

---

## 2. Quickstart

### Prerequisites
- Docker 20.10+
- Docker Compose v2 (`docker compose ...`)

### 1. Configure Slack (optional but recommended)
```bash
cp .env.example .env
# edit .env and set SLACK_WEBHOOK=<your incoming-webhook URL>
```

### 2. Start the stack
```bash
docker compose up -d --build
```

### 3. Open the UIs
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093
- Grafana: http://localhost:3000  (login `admin` / `admin`)
- Sample app:  http://localhost:8000   (try `/`, `/health`, `/work`, `/slow`, `/error`, `/metrics`)

### 4. Generate some traffic for screenshots
**Linux / macOS / WSL:**
```bash
chmod +x scripts/generate_load.sh
./scripts/generate_load.sh 120
```
**Windows PowerShell:**
```powershell
.\scripts\generate_load.ps1 -DurationSeconds 120
```

---

## 3. Repository layout

```
.
├── docker-compose.yml
├── .env.example
├── alertmanager/
│   ├── alertmanager.yml          # routes, receivers, Slack templates
│   └── templates/slack.tmpl      # Slack message format
├── prometheus/
│   ├── prometheus.yml            # scrape + alerting config
│   ├── alert_rules.yml           # firing rules (CPU, latency, probes…)
│   └── recording_rules.yml       # pre-aggregated rules
├── exporters/
│   └── blackbox_exporter/blackbox.yml
├── app/python-exporter/
│   ├── app.py                    # Flask service + Prometheus metrics
│   ├── requirements.txt
│   └── Dockerfile
├── grafana/
│   ├── provisioning/
│   │   ├── datasources/datasource.yml
│   │   └── dashboards/dashboards.yml
│   └── dashboards/
│       ├── monitoring_overview.json   # main dashboard (Task 7)
│       └── node_exporter_dashboard.json
└── scripts/
    ├── generate_load.sh
    └── generate_load.ps1
```

---

## 4. Tasks → deliverables map

| Task | Deliverable                                  | Where                                                |
|-----:|----------------------------------------------|------------------------------------------------------|
| 1    | Docker Compose stack on a shared network     | `docker-compose.yml`                                  |
| 2    | Node Exporter (CPU/memory/disk)              | `prometheus/prometheus.yml` job `node`               |
| 3    | Custom Python app with metrics               | `app/python-exporter/app.py`                         |
| 4    | Blackbox monitoring of 2+ endpoints          | `prometheus/prometheus.yml` job `blackbox-http`      |
| 5    | At least 3 alert rules                       | `prometheus/alert_rules.yml`                         |
| 6    | Slack integration via Alertmanager           | `alertmanager/alertmanager.yml`, `templates/slack.tmpl` |
| 7    | Grafana dashboard                            | `grafana/dashboards/monitoring_overview.json`        |

---

## 5. PromQL queries used

### System (Node Exporter)
```promql
# CPU usage % per instance
100 * (1 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])))

# Memory usage %
(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100

# Disk usage %
(1 - (node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"}
     / node_filesystem_size_bytes{fstype!~"tmpfs|overlay"})) * 100

# Raw rate query (from task spec)
rate(node_cpu_seconds_total[1m])
node_memory_MemAvailable_bytes
```

### Application
```promql
# Request rate by endpoint
sum by (endpoint) (rate(app_requests_total[1m]))

# p95 latency by endpoint
histogram_quantile(0.95, sum by (le, endpoint) (rate(app_latency_seconds_bucket[5m])))

# 5xx error ratio
sum(rate(app_requests_total{status=~"5.."}[5m]))
  / sum(rate(app_requests_total[5m]))

# Custom gauges
app_queue_size
app_temperature_celsius
```

### Blackbox (external uptime)
```promql
probe_success            # 1 = up, 0 = down
probe_duration_seconds   # latency of the probe
```

---

## 6. Alert rules (`prometheus/alert_rules.yml`)

| Alert                 | Severity | Trigger expression (summary)                                                                 |
|-----------------------|----------|-----------------------------------------------------------------------------------------------|
| `HighCPUUsage`        | warning  | `100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])) by (instance)) > 80` for 2m   |
| `HighMemoryUsage`     | warning  | Memory utilization > 85% for 5m                                                              |
| `HighDiskUsage`       | warning  | Filesystem usage > 85% for 10m                                                                |
| `NodeExporterDown`    | critical | `up{job="node"} == 0` for 1m                                                                  |
| `EndpointDown`        | critical | `probe_success == 0` for 1m                                                                   |
| `SlowEndpoint`        | warning  | `probe_duration_seconds > 2` for 5m                                                           |
| `AppHighLatencyP95`   | warning  | `histogram_quantile(0.95, sum by (le)(rate(app_latency_seconds_bucket[5m]))) > 1` for 2m     |
| `AppHighErrorRate`    | critical | 5xx ratio > 5% for 5m                                                                         |
| `AppHighTemperature`  | critical | `app_temperature_celsius > 75` for 1m                                                         |

### Alerts logic
- **Routing:** the root route in Alertmanager fans out to severity-specific
  receivers (`critical-slack`, `warning-slack`, `info-slack`) using `continue: true`
  so a copy is also delivered to the `default-slack` fallback.
- **Grouping:** alerts are grouped by `alertname`, `severity` and `instance`
  with `group_wait=30s`, `group_interval=5m`, `repeat_interval=1h`.
- **Inhibition:** a firing `critical` alert for the same alertname/instance
  inhibits the matching `warning` so we don't double-page operators.
- **Resolved notifications:** every receiver has `send_resolved: true` so
  Slack also gets an "[RESOLVED]" message when an alert clears.

---

## 7. Slack integration (Task 6)

`docker-compose.yml` injects the `SLACK_WEBHOOK` environment variable into the
Alertmanager container. A small entrypoint shim substitutes the literal
placeholder `__SLACK_WEBHOOK__` in `alertmanager.yml` with the real URL at
container start, which is the simplest way to keep the webhook out of git.

To verify the integration:
```bash
# Manually fire a test alert via the Alertmanager API
curl -H "Content-Type: application/json" -X POST \
  -d '[{"labels":{"alertname":"TestAlert","severity":"critical","instance":"localhost"},"annotations":{"summary":"Test summary","description":"This is a test"}}]' \
  http://localhost:9093/api/v1/alerts
```
You should see a Slack message in the configured channel within a few seconds.

---

## 8. Sample application metrics (Task 3)

`app/python-exporter/app.py` is a small Flask service that automatically
records request count + latency for every route via `before_request`/
`after_request` hooks, plus two custom gauges that simulate business metrics.

Exposed on `GET http://localhost:8000/metrics`:

| Metric                                       | Type      | Labels                       |
|----------------------------------------------|-----------|------------------------------|
| `app_requests_total`                         | Counter   | `method`, `endpoint`, `status` |
| `app_latency_seconds` (`_bucket/_sum/_count`)| Histogram | `endpoint`                   |
| `app_queue_size`                             | Gauge     | —                            |
| `app_temperature_celsius`                    | Gauge     | —                            |

Sample `/metrics` snippet:
```
# HELP app_requests_total Total HTTP requests handled by the app
# TYPE app_requests_total counter
app_requests_total{method="GET",endpoint="index",status="200"} 12.0
# HELP app_latency_seconds HTTP request latency in seconds
# TYPE app_latency_seconds histogram
app_latency_seconds_bucket{endpoint="work",le="0.5"} 8.0
app_latency_seconds_count{endpoint="work"} 12.0
# HELP app_queue_size Simulated background queue size
# TYPE app_queue_size gauge
app_queue_size 47.0
```

---

## 9. Dashboards (Task 7)

`grafana/dashboards/monitoring_overview.json` is auto-provisioned and contains:

1. CPU usage % per instance (with thresholds)
2. Memory usage % per instance
3. Disk usage % per mountpoint
4. Application request rate (req/s) by endpoint
5. Application p95 latency by endpoint
6. Endpoint availability (probe_success) as colored stat panels
7. Probe duration (s) per endpoint
8. Custom metrics (queue size + temperature)

A second dashboard (`node_exporter_dashboard.json`) keeps the lab's original
Node Exporter quick-look view.

---

## 10. Deliverables checklist

- [x] `docker-compose.yml`
- [x] Prometheus + Alertmanager + Grafana + Node Exporter + Blackbox + sample app, all on `monitor-net`
- [x] Application code with Counter / Histogram / custom Gauge metrics
- [x] At least 2 Blackbox targets (`https://www.google.com`, `https://www.github.com`, plus the internal app `/health`)
- [x] At least 3 alert rules (we ship 9 across 3 groups)
- [x] Slack-integrated Alertmanager configuration
- [x] Provisioned Grafana dashboard with CPU / Memory / Request rate / p95 latency / Endpoint availability panels
- [x] JSON export of dashboard (committed at `grafana/dashboards/monitoring_overview.json`)
- [ ] Screenshots: Prometheus targets page, Grafana dashboard, Slack alert message *(add to `docs/screenshots/` after running the stack)*

---

## 11. License
MIT
