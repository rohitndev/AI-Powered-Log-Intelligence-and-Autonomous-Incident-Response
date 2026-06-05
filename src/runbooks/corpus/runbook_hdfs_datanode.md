# Runbook: HDFS DataNode Failure / Under-Replicated Blocks

**Symptoms**: `Slow BlockReceiver write to disk`, `DataNode heartbeat delayed`,
`java.io.IOException: Connection refused`, `under-replicated` blocks.

**Likely root cause**: A DataNode is unreachable or its disk is saturated,
causing the NameNode to mark blocks under-replicated and write paths to stall.

**Resolution steps**:
1. Run `hdfs dfsadmin -report` to find dead/decommissioning DataNodes.
2. Check disk health and IO wait on the affected node (`iostat`, `dmesg`).
3. Restart the DataNode service if the process is hung.
4. Trigger re-replication: `hdfs dfs -setrep -w 3 /path`.
5. If hardware is failing, decommission the node and rebalance.

**Severity**: High — data durability and write availability at risk.
