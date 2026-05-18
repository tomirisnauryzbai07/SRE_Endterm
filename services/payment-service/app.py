import os
import time
from functools import wraps

from flask import Flask, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

SERVICE_NAME = "payment-service"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "5003"))

REQUEST_COUNT = Counter(
    "payment_requests_total",
    "Total number of HTTP requests handled by the payment service",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "payment_request_latency_seconds",
    "Latency of HTTP requests handled by the payment service",
    ["method", "endpoint"],
)
PAYMENT_OUTCOMES = Counter(
    "payment_transactions_total",
    "Payment transaction outcomes",
    ["status"],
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


@app.route("/payments", methods=["POST"])
@instrument("create_payment")
def create_payment():
    payload = request.get_json(silent=True) or {}
    amount = float(payload.get("amount", 0))
    order_id = payload.get("order_id")

    if not order_id or amount <= 0:
        PAYMENT_OUTCOMES.labels("invalid").inc()
        return jsonify({"error": "order_id and positive amount are required"}), 400

    PAYMENT_OUTCOMES.labels("approved").inc()
    return jsonify(
        {
            "payment_id": f"pay-{order_id}",
            "order_id": order_id,
            "amount": amount,
            "status": "approved",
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
