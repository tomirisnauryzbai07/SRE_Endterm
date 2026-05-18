# Incident Postmortem

## Summary

An incident was simulated on `order-service` by setting `ORDER_DB_READY=false`. This reproduces the assignment scenario where the order workflow becomes unavailable due to incorrect database configuration.

## Timeline

1. `T0`: Deployment is healthy and Prometheus confirms all service targets are up.
2. `T+1 min`: `order-service` is restarted with `ORDER_DB_READY=false`.
3. `T+2 min`: `/health` starts returning `503`, `OrderServiceDown` or elevated error indicators appear in monitoring.
4. `T+5 min`: Logs and environment inspection identify invalid database readiness configuration.
5. `T+7 min`: `ORDER_DB_READY` is reverted to `true` and the service is restarted.
6. `T+8 min`: Order creation succeeds again and latency/error metrics normalize.

## Impact

1. New order creation requests fail with HTTP `503`.
2. Payment and notification services remain healthy, causing partial rather than total outage.
3. Availability objective for `order-service` is temporarily breached.

## Root Cause

The order service depends on a valid database state to process writes. An incorrect configuration flag is used here to simulate the same operational effect as a broken database connection or invalid credentials.

## Resolution

1. Identify failed readiness and health checks.
2. Validate the `ORDER_DB_READY` environment variable.
3. Restore the correct value and redeploy the service.
4. Confirm recovery by re-running order creation and validating Prometheus metrics.

## Preventive Actions

1. Store critical configuration in version-controlled manifests and ConfigMaps only.
2. Add pre-deployment validation for required environment variables.
3. Alert on repeated `503` responses from `order-service`.
4. Extend smoke tests to cover end-to-end order creation after each deployment.
