from sqlalchemy import inspect,MetaData,Table,select
def verify_revisions(db,expected,*,table_name="alembic_version",schema=None):
    wanted=frozenset(expected)
    if not wanted or any(not isinstance(v,str) or not v for v in wanted):raise ValueError("Expected revisions required")
    with db.engine.connect() as conn:
        if not inspect(conn).has_table(table_name,schema=schema):raise RuntimeError("Migration version table missing")
        table=Table(table_name,MetaData(),schema=schema,autoload_with=conn)
        if "version_num" not in table.c:raise RuntimeError("Invalid version table")
        actual=frozenset(conn.scalars(select(table.c.version_num)))
    if actual!=wanted:raise RuntimeError("Deployed migration revisions differ")
    return sorted(actual)
