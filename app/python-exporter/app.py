"""Sample instrumented application.

Exposes a small Flask HTTP API at :8000 and Prometheus metrics on /metrics.
Metrics:
  - app_requests_total{method,endpoint,status}  (Counter)
  - app_latency_seconds{endpoint}               (Histogram)
  - app_queue_size                              (Gauge - custom metric)
  - app_temperature_celsius                     (Gauge - custom metric)
"""
import os
import random
import threading
import time

from flask import Flask, jsonify, request
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

REQUESTS = Counter(
    "app_requests_total",
    "Total HTTP requests handled by the app",
    ["method", "endpoint", "status"],
)
LATENCY = Histogram(
    "app_latency_seconds",
    "HTTP request latency in seconds",
    ["endpoint"],
    buckets=[0.05, 0.1, 0.2, 0.5, 1, 2, 5],
)
QUEUE_SIZE = Gauge("app_queue_size", "Simulated background queue size")
TEMPERATURE = Gauge("app_temperature_celsius", "Simulated temperature reading")

app = Flask(__name__)


@app.before_request
def _start_timer():
    request._start_time = time.perf_counter()


@app.after_request
def _record_metrics(response):
    endpoint = request.endpoint or "unknown"
    elapsed = time.perf_counter() - getattr(request, "_start_time", time.perf_counter())
    LATENCY.labels(endpoint=endpoint).observe(elapsed)
    REQUESTS.labels(
        method=request.method,
        endpoint=endpoint,
        status=str(response.status_code),
    ).inc()
    return response


@app.route("/")
def index():
    return jsonify(message="Hello from the sample monitored app", status="ok")


@app.route("/health")
def health():
    return jsonify(status="healthy"), 200


@app.route("/work")
def work():
    """Simulate variable workload latency."""
    delay = abs(random.gauss(0.2, 0.15))
    time.sleep(delay)
    return jsonify(processed=True, took=delay)


@app.route("/slow")
def slow():
    """Endpoint that occasionally exceeds the 1s p95 latency threshold."""
    delay = random.choice([0.1, 0.3, 0.7, 1.5, 2.5])
    time.sleep(delay)
    return jsonify(processed=True, took=delay)


@app.route("/error")
def error():
    return jsonify(error="boom"), 500


@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


def background_simulator():
    """Continuously update the custom gauges so dashboards have live data."""
    while True:
        QUEUE_SIZE.set(random.randint(0, 100))
        TEMPERATURE.set(30 + 50 * random.random())
        time.sleep(2)


if __name__ == "__main__":
    t = threading.Thread(target=background_simulator, daemon=True)
    t.start()
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
