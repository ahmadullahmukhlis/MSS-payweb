from sqlalchemy import text

def blocked_transactions(db,*,limit=50):
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
    if db.engine.dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    statement=text("""SELECT pid, cardinality(pg_blocking_pids(pid)) AS blockers,
        wait_event_type, wait_event FROM pg_stat_activity
        WHERE datname=current_database() AND cardinality(pg_blocking_pids(pid))>0
        ORDER BY pid LIMIT :limit""")
    with db.engine.connect() as c:return [dict(row) for row in c.execute(statement,{"limit":limit}).mappings()]

def lock_inspection_rows(rows):
    from itertools import islice
    rows=tuple(islice(rows,501));seen=set();out=[]
    if len(rows)>500: raise ValueError("Too many blocked transactions")
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"pid","blockers","wait_event_type","wait_event"} or type(row["pid"]) is not int or row["pid"]<1 or row["pid"] in seen or type(row["blockers"]) is not int or row["blockers"]<1 or any(row[k] is not None and not isinstance(row[k],str) for k in ("wait_event_type","wait_event")): raise ValueError("Invalid lock row")
        seen.add(row["pid"]);out.append(dict(row))
    return tuple(out)

def lock_inspection_summary(rows):
    rows=lock_inspection_rows(rows)
    return {"blocked":len(rows),"blocker_edges":sum(r["blockers"] for r in rows),"max_blockers":max((r["blockers"] for r in rows),default=0)}

def lock_wait_types(rows):
    from collections import Counter
    return dict(Counter(r["wait_event_type"] for r in lock_inspection_rows(rows)))

def lock_wait_events(rows):
    from collections import Counter
    return dict(Counter(r["wait_event"] for r in lock_inspection_rows(rows)))

def lock_inspection_rank(rows):
    return tuple(sorted(lock_inspection_rows(rows),key=lambda r:(-r["blockers"],r["pid"])))

def lock_inspection_changes(before,after):
    a={r["pid"] for r in lock_inspection_rows(before)};b={r["pid"] for r in lock_inspection_rows(after)}
    return {"new":tuple(sorted(b-a)),"cleared":tuple(sorted(a-b)),"persistent":tuple(sorted(a&b))}

def lock_inspection_gate(rows,*,max_blocked=0,max_edges=0):
    if any(type(v) is not int or v<0 for v in (max_blocked,max_edges)): raise ValueError("Invalid threshold")
    r=lock_inspection_summary(rows)
    return {**r,"ready":r["blocked"]<=max_blocked and r["blocker_edges"]<=max_edges}

def require_lock_health(rows,**policy):
    report=lock_inspection_gate(rows,**policy)
    if not report["ready"]: raise RuntimeError("Lock budget exceeded")
    return report

def authorized_lock_report(db,*,actor,authorize,limit=50):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or sync_call(authorize,actor) is not True: raise PermissionError("Lock inspection denied")
    rows=lock_inspection_rows(blocked_transactions(db,limit=limit))
    return {"summary":lock_inspection_summary(rows),"wait_types":lock_wait_types(rows),"possibly_truncated":len(rows)==limit}

def lock_inspection_supported(db):
    return db.engine.dialect.name=="postgresql"
