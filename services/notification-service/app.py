import os
import time
from functools import wraps

from flask import Flask, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

SERVICE_NAME = "notification-service"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "5004"))

REQUEST_COUNT = Counter(
    "notification_requests_total",
    "Total number of HTTP requests handled by the notification service",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "notification_request_latency_seconds",
    "Latency of HTTP requests handled by the notification service",
    ["method", "endpoint"],
)
NOTIFICATIONS_SENT = Counter(
    "notifications_sent_total",
    "Notifications sent by channel",
    ["channel"],
)


def instrument(endpoint_name):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            response = func(*args, **kwargs)
            flask_response = response if hasattr(response, "status_code") else jsonify(response)
            status_code = getattr(flask_response, "status_code", 200)
            REQUEST_COUNT.labels(request.method, endpoint_name, status_code).inc()
            REQUEST_LATENCY.labels(request.method, endpoint_name).observe(time.time() - start_time)
            return response

        return wrapper

    return decorator


@app.route("/", methods=["GET"])
@instrument("root")
def home():
    return jsonify({"service": SERVICE_NAME, "status": "running"})


@app.route("/notifications", methods=["POST"])
@instrument("send_notification")
def send_notification():
    payload = request.get_json(silent=True) or {}
    recipient = payload.get("recipient")
    message = payload.get("message")
    channel = payload.get("channel", "email")

    if not recipient or not message:
        return jsonify({"error": "recipient and message are required"}), 400

    NOTIFICATIONS_SENT.labels(channel).inc()
    return jsonify(
        {
            "recipient": recipient,
            "channel": channel,
            "message": message,
            "status": "queued",
        }
    )


@app.route("/health", methods=["GET"])
@instrument("health")
def health():
    return jsonify({"status": "healthy", "service": SERVICE_NAME})


@app.route("/metrics", methods=["GET"])
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=SERVICE_PORT)
