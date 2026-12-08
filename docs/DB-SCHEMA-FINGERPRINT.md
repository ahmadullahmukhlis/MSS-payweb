# Database schema drift fingerprints

Pass the framework SQLAlchemy engine and explicitly managed table names to schema_snapshot. Compare column names, reflected types, nullability and primary keys across deployments on the same database dialect. Indexes, constraints, defaults and views are outside this fingerprint; do not use it as a complete migration gate.

Run `pytest tests/test_db_schema_fingerprint.py`.
