# Presence membership ownership
Heartbeat updates match the existing subject in SQL. A competing first join can never overwrite another subject through a read-then-merge race. Unique-key collisions retry once, then enforce ownership. The test races two file-backed SQLite sessions. PostgreSQL and MySQL concurrency verification remains required.
