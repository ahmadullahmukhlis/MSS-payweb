# Database schema inspection

Use `pyweb db:show` to list tables and `pyweb db:table products` to inspect column types, nullability, primary keys, indexes and foreign keys. Both accept `--json` and `--schema`. SQLAlchemy reflection uses the configured application engine. No application rows, connection credentials or column default expressions are printed. Views, row counts and storage sizes are outside scope. Metadata capabilities depend on the installed database dialect. Regression tests use SQLite; live PostgreSQL and MySQL verification remains pending.
