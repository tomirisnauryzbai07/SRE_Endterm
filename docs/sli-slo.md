# SLI and SLO Definition

## Service Level Indicators

1. Availability: Percentage of successful `/health` and business endpoint responses.
2. Latency: P95 latency of API requests, measured from Prometheus histograms.
3. Error rate: Share of 5xx responses over the rolling 5-minute request volume.
4. Request success rate: Ratio of successful order/payment/notification transactions.

## Service Level Objectives

1. Availability >= 99% monthly for all six microservices.
2. P95 latency <= 200 ms for `auth-service`, `product-service`, and `user-service`.
3. P95 latency <= 300 ms for `order-service` and `payment-service`.
4. Error rate <= 1% over a 5-minute rolling window.
5. Order creation success rate >= 99% when dependencies are healthy.

## Measurement Sources

1. Prometheus `up` metric for service availability.
2. `*_request_latency_seconds` histograms for latency.
3. `*_requests_total` counters partitioned by HTTP status.
4. `orders_processed_total` and `payment_transactions_total` for transaction-level SLIs.
