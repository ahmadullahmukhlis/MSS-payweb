from sqlalchemy import text

def blocked_transactions(db,*,limit=50):
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
    if db.engine.dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    statement=text("""SELECT pid, cardinality(pg_blocking_pids(pid)) AS blockers,
        wait_event_type, wait_event FROM pg_stat_activity
        WHERE datname=current_database() AND cardinality(pg_blocking_pids(pid))>0
        ORDER BY pid LIMIT :limit""")
    with db.engine.connect() as c:return [dict(row) for row in c.execute(statement,{"limit":limit}).mappings()]
