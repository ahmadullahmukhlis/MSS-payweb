from sqlalchemy import inspect,MetaData,Table,select
def verify_revisions(db,expected,*,table_name="alembic_version",schema=None):
    wanted=validate_revisions(expected)
    if not wanted or any(not isinstance(v,str) or not v for v in wanted):raise ValueError("Expected revisions required")
    with db.engine.connect() as conn:
        if not inspect(conn).has_table(table_name,schema=schema):raise RuntimeError("Migration version table missing")
        table=Table(table_name,MetaData(),schema=schema,autoload_with=conn)
        if "version_num" not in table.c:raise RuntimeError("Invalid version table")
        rows=list(conn.scalars(select(table.c.version_num).limit(1001)))
        if len(rows)>1000 or len(rows)!=len(set(rows)):raise ValueError('Invalid deployed revisions')
        actual=validate_revisions(rows)
    if actual!=wanted:raise RuntimeError("Deployed migration revisions differ")
    return sorted(actual)

def validate_revisions(revisions):
    if not isinstance(revisions,(tuple,list,set,frozenset)) or len(revisions)>1000 or any(not isinstance(v,str) or not 1<=len(v)<=255 for v in revisions):raise ValueError("Invalid revision selection")
    return frozenset(revisions)

def deployed_revisions(db,*,table_name="alembic_version",schema=None,limit=1000):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid revision limit")
    with db.engine.connect() as conn:
        if not inspect(conn).has_table(table_name,schema=schema):raise RuntimeError("Migration version table missing")
        table=Table(table_name,MetaData(),schema=schema,autoload_with=conn)
        if "version_num" not in table.c:raise RuntimeError("Invalid version table")
        rows=list(conn.scalars(select(table.c.version_num).limit(limit+1)))
    if len(rows)>limit or len(rows)!=len(set(rows)):raise ValueError("Invalid deployed revisions")
    return tuple(sorted(validate_revisions(rows)))

def missing_revisions(expected,actual):
    return tuple(sorted(validate_revisions(expected)-validate_revisions(actual)))

def unexpected_revisions(expected,actual):
    return missing_revisions(actual,expected)

def revision_matches(expected,actual):
    return validate_revisions(expected)==validate_revisions(actual)

def revision_changes(previous,current):
    before=validate_revisions(previous);after=validate_revisions(current)
    return {"added":tuple(sorted(after-before)),"removed":tuple(sorted(before-after)),"retained":tuple(sorted(before&after))}

def revision_summary(expected,actual):
    return {"expected":tuple(sorted(validate_revisions(expected))),"actual":tuple(sorted(validate_revisions(actual))),"missing":missing_revisions(expected,actual),"unexpected":unexpected_revisions(expected,actual),"matches":revision_matches(expected,actual)}

def revision_report(db,expected,*,table_name="alembic_version",schema=None):
    wanted=validate_revisions(expected)
    if not wanted:raise ValueError("Expected revisions required")
    actual=deployed_revisions(db,table_name=table_name,schema=schema)
    return revision_summary(wanted,actual)

def require_revision_report(report):
    if not revision_matches(report["expected"],report["actual"]):raise RuntimeError("Deployed migration revisions differ")
    return report

def revision_ready(db,expected,*,table_name="alembic_version",schema=None):
    return revision_report(db,expected,table_name=table_name,schema=schema)["matches"]

