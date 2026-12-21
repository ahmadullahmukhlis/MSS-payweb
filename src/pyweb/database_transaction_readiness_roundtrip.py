from sqlalchemy import text

def transaction_ready(db,*,attempts=1):
    if type(attempts) is not int or not 1<=attempts<=5:raise ValueError("Invalid readiness attempts")
    for _ in range(attempts):
        try:
            with db.transaction() as session:ready=session.scalar(text("SELECT 1"))==1
        except Exception:continue
        if ready:return True
    return False

def readiness_attempt_limit(attempts):
    if type(attempts) is not int or not 1<=attempts<=5:raise ValueError("Invalid attempts")
    return attempts


def readiness_probe(db,*,clock=None):
    from time import monotonic
    clock=clock or monotonic;start=clock()
    try:
        with db.transaction() as session:ready=session.scalar(text("SELECT 1"))==1
    except Exception as exc:return {"ready":False,"elapsed":max(0,clock()-start),"error":type(exc).__name__}
    return {"ready":ready,"elapsed":max(0,clock()-start),"error":None}


def readiness_attempts(db,*,attempts=1,clock=None):
    rows=[]
    for _ in range(readiness_attempt_limit(attempts)):
        row=readiness_probe(db,clock=clock);rows.append(row)
        if row["ready"]:break
    return tuple(rows)


def readiness_summary(rows):
    rows=tuple(rows)
    return {"ready":bool(rows) and rows[-1]["ready"],"attempts":len(rows),
            "elapsed":sum(row["elapsed"] for row in rows),"errors":tuple(row["error"] for row in rows if row["error"])}


def readiness_report(db,*,attempts=1,clock=None):
    return readiness_summary(readiness_attempts(db,attempts=attempts,clock=clock))


def readiness_require(db,*,attempts=1):
    report=readiness_report(db,attempts=attempts)
    if not report["ready"]:raise RuntimeError("Database not ready")
    return report


def readiness_connections(databases,*,attempts=1):
    if not isinstance(databases,dict) or not 1<=len(databases)<=50 or any(not isinstance(k,str) or not k for k in databases):
        raise ValueError("Invalid connections")
    readiness_attempt_limit(attempts)
    return {name:readiness_report(db,attempts=attempts) for name,db in databases.items()}


def readiness_failures(reports):
    return tuple(name for name,report in reports.items() if not report["ready"])


def readiness_require_connections(databases,*,attempts=1):
    reports=readiness_connections(databases,attempts=attempts)
    if readiness_failures(reports):raise RuntimeError("Database readiness failed")
    return reports


def readiness_health_payload(databases,*,attempts=1):
    reports=readiness_connections(databases,attempts=attempts)
    return {"ready":not readiness_failures(reports),"connections":{k:v["ready"] for k,v in reports.items()}}
