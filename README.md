# SRE End-Term Project

This repository contains a complete SRE demonstration platform for a distributed six-service microservices system. It includes containerized services, Docker Swarm and Kubernetes orchestration, Terraform-based infrastructure provisioning, Ansible automation, Prometheus and Grafana monitoring, incident simulation, and capacity-planning artifacts.

## Deliverables Included

1. Six microservices: auth, product, order, payment, notification, and user.
2. Docker Compose file compatible with Docker Swarm stack deployment.
3. Kubernetes namespace, deployments, services, monitoring, and autoscaling manifests.
4. Terraform configuration to provision two virtual machines and generate an Ansible inventory.
5. Ansible playbook to prepare Docker Swarm and Kubernetes environments.
6. Prometheus scrape rules, alert rules, Grafana provisioning, and dashboard JSON.
7. Incident postmortem and capacity planning reports.

## Quick Start with Docker Compose

```bash
cd docker
docker compose up --build
```

Useful endpoints:

1. `http://localhost:5001/health` auth-service
2. `http://localhost:5002/products` product-service
3. `http://localhost:5003/orders` order-service
4. `http://localhost:5004/health` payment-service
5. `http://localhost:5005/health` notification-service
6. `http://localhost:5006/users` user-service
7. `http://localhost:9090` Prometheus
8. `http://localhost:3000` Grafana

## Docker Swarm

```bash
docker swarm init
docker stack deploy -c docker/docker-compose.yml sre-app
```

## Kubernetes

```bash
kubectl apply -f kubernetes/namespace.yaml
kubectl apply -f kubernetes/configmap.yaml
kubectl apply -f kubernetes/services.yaml
kubectl apply -f kubernetes/hpa.yaml
kubectl apply -f kubernetes/monitoring.yaml
```

## Incident Simulation

The documented incident can be reproduced by setting `ORDER_DB_READY=false` for the `order-service`. While the flag is false:

1. `GET /health` returns `503`.
2. `POST /orders` returns `503`.
3. Prometheus and Grafana show degraded availability and elevated failures.

## IaC and Automation

1. Copy `terraform/terraform.tfvars.example` to `terraform.tfvars` and fill in AWS-specific values.
2. Run `terraform init && terraform apply`.
3. Use the generated inventory or `ansible/inventory.ini.example`.
4. Run `ansible-playbook -i inventory.ini.example deploy.yml`.

## SRE Documentation

1. Architecture: [docs/architecture.md](docs/architecture.md)
2. SLI/SLOs: [docs/sli-slo.md](docs/sli-slo.md)
3. Incident report: [reports/incident-postmortem.md](reports/incident-postmortem.md)
4. Capacity planning: [reports/capacity-planning.md](reports/capacity-planning.md)
