import os
import time
from functools import wraps

from flask import Flask, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

SERVICE_NAME = "user-service"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "5005"))

REQUEST_COUNT = Counter(
    "user_requests_total",
    "Total number of HTTP requests handled by the user service",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "user_request_latency_seconds",
    "Latency of HTTP requests handled by the user service",
    ["method", "endpoint"],
)

USERS = [
    {"id": 1, "name": "Tomiris", "email": "admin@example.com", "tier": "gold"},
    {"id": 2, "name": "Aruzhan", "email": "user@example.com", "tier": "standard"},
]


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
    return jsonify({"service": SERVICE_NAME, "status": "running", "profiles": len(USERS)})


@app.route("/users", methods=["GET"])
@instrument("list_users")
def list_users():
    return jsonify({"users": USERS})


@app.route("/users/<int:user_id>", methods=["GET"])
@instrument("get_user")
def get_user(user_id):
    user = next((item for item in USERS if item["id"] == user_id), None)
    if not user:
        return jsonify({"error": "user not found"}), 404
    return jsonify(user)


@app.route("/health", methods=["GET"])
@instrument("health")
def health():
    return jsonify({"status": "healthy", "service": SERVICE_NAME})


@app.route("/metrics", methods=["GET"])
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=SERVICE_PORT)
