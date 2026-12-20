# SQLite migration transaction hotfix

The released/installed legacy runner could call `BEGIN IMMEDIATE` after SQLAlchemy's begin listener had already opened a SQLite transaction. Current dev delegates BEGIN to the Database listener. This change reinforces explicit Python 3.12+ DBAPI transaction control, scopes SQLite migration work in a single transaction context, and makes CLI diagnostics concise.

- One BEGIN IMMEDIATE per migration operation; schema and migration history commit or roll back together on SQLite.
- Keep SQLite foreign key enforcement and default normal transaction mode.
- Keep PostgreSQL and MySQL/MariaDB advisory lock paths unchanged.
- Successful CLI prints applied migration names and count, or an up-to-date message.
- Default CLI failures report safe guidance and exit 1; opt into sensitive diagnostics with `pyweb --debug migrate`.
- Installed-wheel smoke runs status, migrate twice and history on Python 3.11/3.12/3.13.

## Upgrade an existing uv tool from reviewed dev

```bash
uv tool install --force --python 3.13 'mss-pyweb @ git+https://github.com/ahmadullahmukhlis/MSS-payweb.git@dev'
pyweb --version
pyweb migrate:status
pyweb migrate
pyweb migrate:status
```

Back up the configured database before migrating. Do not delete the database, migration ledger, or project migration files. PostgreSQL/MySQL transactional DDL behavior differs; SQLite guarantees do not apply to them.

Regression suite: `python -m pytest tests/test_sqlite_migration_hotfix.py tests/test_migration_lifecycle.py tests/test_migration_generator.py -q`.
