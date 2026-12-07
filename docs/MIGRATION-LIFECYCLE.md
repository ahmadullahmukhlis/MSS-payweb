# Migration lifecycle
Existing migrate, migrate:status and migrate:rollback commands remain compatible. New migrate:plan [--rollback] [--steps N], migrate:history and migrate:step N [--rollback] commands expose planned changes, applied filenames and bounded execution.

Migration operations use one locked connection. PostgreSQL uses a session advisory lock, MySQL/MariaDB a database-specific named lock, and SQLite BEGIN IMMEDIATE. SQLite batches are atomic where migrations do not manually commit. PostgreSQL commits each successful migration; MySQL DDL may implicitly commit, so recovery may require manual repair. Migrations must not commit, close or replace the managed connection. Run one deployment coordinator. Lock release failure invalidates the connection. PostgreSQL lock waiting has no explicit deadline.

Missing applied files block upgrades and rollbacks. History retains the existing filename schema. Plan/history can initialize the history table and are not dry-run SQL renderers. Automatic migration generation, checksums, schema dumps/squashing and server-database validation remain outstanding.

Run python -m pytest -q tests/test_migration_lifecycle.py.
