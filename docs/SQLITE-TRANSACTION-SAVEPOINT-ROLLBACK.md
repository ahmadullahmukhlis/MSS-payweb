# Fix SQLite outer rollback when first write occurs inside a savepoint

Use explicit SQLAlchemy-controlled BEGIN on SQLite so a released savepoint remains inside the outer transaction. This addresses Python sqlite3 legacy transaction behavior, including the webhook inbox rollback regression. PostgreSQL/MySQL configuration is unchanged. Do not mix this configuration with manual autocommit/isolation changes. Multi-connection concurrency and full regression checks remain required.
