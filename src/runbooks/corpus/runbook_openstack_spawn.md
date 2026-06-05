# Runbook: OpenStack Nova Instance Spawn Failures

**Symptoms**: `failed to spawn: TimeoutError`, `host memory pressure high`,
`volume attach failed`, growing response sizes on `/v2/servers`.

**Likely root cause**: Compute host memory pressure or a Cinder volume backend
timeout prevents Nova from completing instance spawn within the deadline.

**Resolution steps**:
1. Check host memory/CPU with `nova hypervisor-stats` and `free -m`.
2. Inspect `nova-compute` and `cinder-volume` logs for the failing instance ID.
3. Migrate workloads off the pressured host (`nova live-migration`).
4. Verify the storage backend (Ceph/LVM) latency and recover stuck volumes.
5. Re-schedule the failed instances once capacity is restored.

**Severity**: Medium-High — provisioning impacted, existing VMs stable.
