from sqlalchemy import select,func
def verify_row_count(session,table,*,minimum=0,maximum=None):
    if type(minimum) is not int or minimum<0 or (maximum is not None and (type(maximum) is not int or maximum<minimum)):raise ValueError("Invalid count bounds")
    count=session.scalar(select(func.count()).select_from(table))
    if count<minimum or (maximum is not None and count>maximum):raise RuntimeError("Migration row count outside bounds")
    return count

def validate_bounds(minimum,maximum):
    if type(minimum) is not int or minimum<0 or (maximum is not None and (type(maximum) is not int or maximum<minimum)):
        raise ValueError("Invalid row bounds")
    return minimum,maximum

def row_count(session,table,*,predicate=None):
    statement=select(func.count()).select_from(table)
    if predicate is not None:
        statement=statement.where(predicate)
    return session.scalar(statement)

def count_within_bounds(count,*,minimum=0,maximum=None):
    validate_bounds(minimum,maximum)
    if type(count) is not int or count<0:
        raise ValueError("Invalid row count")
    return count>=minimum and (maximum is None or count<=maximum)

def count_report(session,table,*,minimum=0,maximum=None,predicate=None):
    validate_bounds(minimum,maximum)
    count=row_count(session,table,predicate=predicate)
    return {"count":count,"minimum":minimum,"maximum":maximum,"valid":count_within_bounds(count,minimum=minimum,maximum=maximum)}

def require_filtered_count(session,table,*,minimum=0,maximum=None,predicate=None):
    report=count_report(session,table,minimum=minimum,maximum=maximum,predicate=predicate)
    if not report["valid"]:
        raise RuntimeError("Migration row count outside bounds")
    return report["count"]

def snapshot_counts(session,tables):
    if not isinstance(tables,dict) or not 1<=len(tables)<=100 or any(not isinstance(n,str) or not n for n in tables):
        raise ValueError("Invalid table selection")
    return {n:row_count(session,t) for n,t in tables.items()}

def count_deltas(previous,current):
    if previous.keys()!=current.keys() or any(type(v) is not int or v<0 for v in (*previous.values(),*current.values())):
        raise ValueError("Inconsistent snapshots")
    return {n:current[n]-v for n,v in previous.items()}

def reconciliation_report(previous,current,*,expected=None):
    deltas=count_deltas(previous,current)
    expected={n:0 for n in deltas} if expected is None else expected
    if expected.keys()!=deltas.keys() or any(type(v) is not int for v in expected.values()):
        raise ValueError("Invalid expected deltas")
    return {"deltas":deltas,"mismatches":{n:{"actual":v,"expected":expected[n]} for n,v in deltas.items() if v!=expected[n]}}

def require_reconciled(previous,current,*,expected=None):
    report=reconciliation_report(previous,current,expected=expected)
    if report["mismatches"]:
        raise RuntimeError("Migration reconciliation failed")
    return report

def verify_after_operation(session,tables,operation,*,expected=None):
    if not session.in_transaction() or not callable(operation):
        raise RuntimeError("Active caller-owned transaction and operation required")
    before=snapshot_counts(session,tables)
    result=operation(session)
    after=snapshot_counts(session,tables)
    return {"result":result,**require_reconciled(before,after,expected=expected)}
