# Capacity Planning

## Observations

1. `order-service` and `payment-service` are the most resource-sensitive components because they participate in the synchronous purchase flow.
2. Prometheus write load and Grafana reads stay comparatively light for this topology.
3. PostgreSQL becomes the first scaling bottleneck when order volume increases.

## Strategy

1. Horizontal scaling:
   Run two replicas for core services by default and scale `order-service` to five pods with the Kubernetes HPA.
2. Vertical scaling:
   Increase CPU and memory reservations for the database and order-processing services during peak traffic.
3. Data layer optimization:
   Add connection pooling, indexes, and read replicas when persistent storage is introduced.
4. Monitoring-driven thresholds:
   Trigger scaling reviews when P95 latency exceeds 200-300 ms or CPU utilization remains above 70%.

## Suggested Load Test Targets

1. Baseline: 20 requests/second sustained for 10 minutes.
2. Peak: 50 requests/second burst for 5 minutes on `/orders`.
3. Failure drill: Run peak traffic while forcing `ORDER_DB_READY=false` to validate alerting and recovery.
