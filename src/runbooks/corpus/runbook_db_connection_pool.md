# Runbook: Database Connection Pool Exhaustion

**Symptoms**: `connection pool exhausted`, rising `latency_ms`, HTTP 500 on
`/api/v1/orders` and `/api/v1/checkout`, "Slow query detected on orders table".

**Likely root cause**: A spike in slow queries holds connections open until the
pool is drained. Often triggered by a missing index after a schema change or a
long-running analytical query on the primary.

**Resolution steps**:
1. Check active vs. max connections: `SELECT count(*) FROM pg_stat_activity;`
2. Identify slow queries and terminate the worst offenders with `pg_terminate_backend`.
3. Temporarily raise `max_connections` / pool size to relieve pressure.
4. Add or restore the missing index on the `orders` table.
5. Roll back the most recent schema migration if it correlates with onset.

**Severity**: High — customer-facing checkout impact.
