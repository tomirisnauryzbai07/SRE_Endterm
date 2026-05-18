# Architecture Overview

## Core Services

1. `auth-service`: login and token validation endpoints.
2. `product-service`: product catalog retrieval.
3. `order-service`: order creation and downstream orchestration.
4. `payment-service`: payment approval simulation.
5. `notification-service`: notification dispatch simulation.
6. `user-service`: user profile retrieval.

## Supporting Components

1. PostgreSQL and Redis as stateful dependencies.
2. Prometheus for metrics scraping and alert evaluation.
3. Grafana for dashboards and operational visibility.
4. Docker Swarm and Kubernetes for comparative orchestration.
5. Terraform for VM provisioning and Ansible for configuration management.

## Request Flow

1. A user authenticates through `auth-service`.
2. Product and user profile data are retrieved from their dedicated services.
3. `order-service` accepts an order request and calls `payment-service`.
4. After payment approval, `notification-service` queues a confirmation message.
5. Prometheus scrapes each service and Grafana visualizes latency, availability, and error indicators.
