import os
import time
from functools import wraps

from flask import Flask, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = Flask(__name__)

SERVICE_NAME = "product-service"
SERVICE_PORT = int(os.getenv("SERVICE_PORT", "5001"))

REQUEST_COUNT = Counter(
    "product_requests_total",
    "Total number of HTTP requests handled by the product service",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "product_request_latency_seconds",
    "Latency of HTTP requests handled by the product service",
    ["method", "endpoint"],
)

PRODUCTS = [
    {"id": 1, "name": "Laptop", "price": 1200, "stock": 12},
    {"id": 2, "name": "Headphones", "price": 180, "stock": 30},
    {"id": 3, "name": "Mechanical Keyboard", "price": 140, "stock": 18},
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
    return jsonify(
        {
            "service": SERVICE_NAME,
            "status": "running",
            "message": "Product catalog is available",
            "items": len(PRODUCTS),
        }
    )


@app.route("/products", methods=["GET"])
@instrument("list_products")
def list_products():
    return jsonify({"products": PRODUCTS})


@app.route("/products/<int:product_id>", methods=["GET"])
@instrument("get_product")
def get_product(product_id):
    product = next((item for item in PRODUCTS if item["id"] == product_id), None)
    if not product:
        return jsonify({"error": "product not found"}), 404
    return jsonify(product)


@app.route("/health", methods=["GET"])
@instrument("health")
def health():
    return jsonify({"status": "healthy", "service": SERVICE_NAME, "catalog_size": len(PRODUCTS)})


@app.route("/metrics", methods=["GET"])
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=SERVICE_PORT)
