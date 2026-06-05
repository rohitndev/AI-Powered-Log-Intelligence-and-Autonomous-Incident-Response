# Post-mortem: Checkout Outage (Connection Pool Saturation)

**Impact**: 38-minute partial outage of the checkout API. ~12% of orders failed.

**Timeline**:
- T-30m: Latency on `/api/v1/orders` began creeping up; slow-query warnings appeared.
- T-12m: Connection pool usage crossed 80%; warn-rate doubled.
- T+0:   Pool exhausted, HTTP 500s served to customers.
- T+38m: Mitigated by terminating slow queries and restoring an index.

**Root cause**: A deploy removed an index used by the orders listing query. Under
peak load the un-indexed scan held connections long enough to drain the pool.

**What worked**: Early latency drift was visible 30 minutes before customer impact.

**Action items**:
1. Add a pre-deploy check for dropped indexes on hot tables.
2. Alert on connection-pool utilisation > 70%, not just on errors.
3. Keep this scenario in the anomaly-detection regression set.
