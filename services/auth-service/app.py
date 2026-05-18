import os
import time
from functools import wraps

from flask import Flask, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

SERVICE_NAME = "auth-service"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "5000"))

REQUEST_COUNT = Counter(
    "auth_requests_total",
    "Total number of HTTP requests handled by the auth service",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "auth_request_latency_seconds",
    "Latency of HTTP requests handled by the auth service",
    ["method", "endpoint"],
)
LOGIN_ATTEMPTS = Counter(
    "auth_login_attempts_total",
    "Total login attempts by outcome",
    ["outcome"],
)

TOKENS = {
    "admin@example.com": "token-admin",
    "user@example.com": "token-user",
}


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
    return jsonify(
        {
            "service": SERVICE_NAME,
            "status": "running",
            "message": "Authentication service is operational",
            "endpoints": ["/login", "/validate", "/health", "/metrics"],
        }
    )


@app.route("/login", methods=["POST"])
@instrument("login")
def login():
    payload = request.get_json(silent=True) or {}
    email = payload.get("email", "")
    password = payload.get("password", "")

    if not email or not password:
        LOGIN_ATTEMPTS.labels("invalid_request").inc()
        return jsonify({"error": "email and password are required"}), 400

    if password != "sre-demo":
        LOGIN_ATTEMPTS.labels("denied").inc()
        return jsonify({"error": "invalid credentials"}), 401

    LOGIN_ATTEMPTS.labels("success").inc()
    return jsonify(
        {
            "message": "login successful",
            "token": TOKENS.get(email, "token-guest"),
            "user": {
                "email": email,
                "role": "admin" if email == "admin@example.com" else "customer",
            },
        }
    )


@app.route("/validate", methods=["GET"])
@instrument("validate")
def validate():
    token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    is_valid = token in TOKENS.values()
    return jsonify({"valid": is_valid, "token": token or None})


@app.route("/health", methods=["GET"])
@instrument("health")
def health():
    return jsonify({"status": "healthy", "service": SERVICE_NAME})


@app.route("/metrics", methods=["GET"])
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=SERVICE_PORT)
