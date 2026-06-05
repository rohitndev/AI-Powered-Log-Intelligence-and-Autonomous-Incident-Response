# Runbook: BGL Supercomputer Kernel / Hardware Faults

**Symptoms**: `L3 ECC errors accumulating`, `torus link retraining`,
`machine check interrupt ... unrecoverable`, `kernel panic - not syncing`.

**Likely root cause**: Accumulating correctable ECC errors on a node escalate
to an uncorrectable machine-check, leading to a kernel panic. Often a failing
memory module or an unstable torus interconnect link.

**Resolution steps**:
1. Correlate RAS logs to the specific node/midplane reporting ECC growth.
2. Drain the job from the affected node and mark it offline in the scheduler.
3. Run memory diagnostics; replace the suspect DIMM if errors persist.
4. Re-seat / replace the torus link cable if retraining attempts recur.
5. Return the node to the pool only after a clean burn-in.

**Severity**: High — risk of job loss and cascading node failures.
