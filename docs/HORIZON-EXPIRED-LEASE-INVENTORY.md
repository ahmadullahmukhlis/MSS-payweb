# Add operator-scoped expired queue lease inventory

Call expired_leases with trusted registered job names and an explicit operator policy. It reports running jobs whose lease deadline has passed, excluding credentials, payloads, and error text. It does not cancel or reclaim work; normal queue claim semantics remain responsible for recovery. Running handlers may still be executing.
