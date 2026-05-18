import os
import time
from functools import wraps

import requests
from flask import Flask, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

app = Flask(__name__)

SERVICE_NAME = "order-service"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "5002"))
PAYMENT_SERVICE_URL = os.getenv("PAYMENT_SERVICE_URL", "http://payment-service:5003")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:5004")
REQUEST_TIMEOUT_SECONDS = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "2"))

REQUEST_COUNT = Counter(
    "order_requests_total",
    "Total number of HTTP requests handled by the order service",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "order_request_latency_seconds",
    "Latency of HTTP requests handled by the order service",
    ["method", "endpoint"],
)
ORDER_OUTCOMES = Counter(
    "orders_processed_total",
    "Order processing outcomes",
    ["status"],
)
DEPENDENCY_HEALTH = Gauge(
    "order_dependency_health",
    "Dependency health from the perspective of the order service",
    ["dependency"],
)

ORDERS = []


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


def order_db_ready():
    return os.getenv("ORDER_DB_READY", "true").lower() == "true"


def post_json(url, payload, dependency_name):
    try:
        response = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
        DEPENDENCY_HEALTH.labels(dependency_name).set(1 if response.ok else 0)
        return response
    except requests.RequestException:
        DEPENDENCY_HEALTH.labels(dependency_name).set(0)
        raise


@app.route("/", methods=["GET"])
@instrument("root")
def home():
    return jsonify(
        {
            "service": SERVICE_NAME,
            "status": "running",
            "message": "Order service is ready",
            "incident_toggle": "set ORDER_DB_READY=false to simulate the documented incident",
        }
    )


@app.route("/orders", methods=["GET"])
@instrument("list_orders")
def list_orders():
    return jsonify({"orders": ORDERS, "count": len(ORDERS)})


@app.route("/orders", methods=["POST"])
@instrument("create_order")
def create_order():
    if not order_db_ready():
        ORDER_OUTCOMES.labels("db_unavailable").inc()
        return (
            jsonify(
                {
                    "error": "database configuration invalid",
                    "hint": "Set ORDER_DB_READY=true and restart the service to recover",
                }
            ),
            503,
        )

    payload = request.get_json(silent=True) or {}
    user_id = payload.get("user_id")
    product_id = payload.get("product_id")
    amount = float(payload.get("amount", 0))

    if not user_id or not product_id or amount <= 0:
        ORDER_OUTCOMES.labels("invalid_request").inc()
        return jsonify({"error": "user_id, product_id and positive amount are required"}), 400

    order_id = len(ORDERS) + 1
    payment_response = post_json(
        f"{PAYMENT_SERVICE_URL}/payments",
        {"order_id": order_id, "amount": amount},
        "payment-service",
    )
    if not payment_response.ok:
        ORDER_OUTCOMES.labels("payment_failed").inc()
        return jsonify({"error": "payment failed"}), 502

    notification_response = post_json(
        f"{NOTIFICATION_SERVICE_URL}/notifications",
        {
            "recipient": f"user-{user_id}@example.com",
            "message": f"Order {order_id} created successfully",
            "channel": "email",
        },
        "notification-service",
    )
    if not notification_response.ok:
        ORDER_OUTCOMES.labels("notification_failed").inc()
        return jsonify({"error": "notification dispatch failed"}), 502

    order = {
        "order_id": order_id,
        "user_id": user_id,
        "product_id": product_id,
        "amount": amount,
        "status": "confirmed",
    }
    ORDERS.append(order)
    ORDER_OUTCOMES.labels("success").inc()
    return jsonify(
        {
            "order": order,
            "payment": payment_response.json(),
            "notification": notification_response.json(),
        }
    ), 201


@app.route("/health", methods=["GET"])
@instrument("health")
def health():
    if not order_db_ready():
        return (
            jsonify(
                {
                    "status": "unhealthy",
                    "service": SERVICE_NAME,
                    "reason": "ORDER_DB_READY=false simulates misconfigured database access",
                }
            ),
            503,
        )
    return jsonify({"status": "healthy", "service": SERVICE_NAME, "orders": len(ORDERS)})


@app.route("/metrics", methods=["GET"])
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    DEPENDENCY_HEALTH.labels("payment-service").set(1)
    DEPENDENCY_HEALTH.labels("notification-service").set(1)
    app.run(host="0.0.0.0", port=SERVICE_PORT)
