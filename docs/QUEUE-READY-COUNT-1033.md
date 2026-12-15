# Expose ready-job counts independently of delayed queue backlog

Queue.ready_count counts available pending jobs for registered handlers, optionally for one handler. It is telemetry, not a claim or guarantee of execution.
