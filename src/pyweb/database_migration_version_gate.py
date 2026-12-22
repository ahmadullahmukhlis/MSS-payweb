from alembic.runtime.migration import MigrationContext
from itertools import islice
import re

def revision_status(db,expected):
    if isinstance(expected,str): raise ValueError("Expected revision inventory")
    rows=list(islice(expected,101))
    if not 1<=len(rows)<=100 or any(not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",v) for v in rows) or len(set(rows))!=len(rows):
        raise ValueError("Expected unique revision identifiers")
    wanted=frozenset(rows)
    with db.engine.connect() as connection:
        actual=frozenset(MigrationContext.configure(connection).get_current_heads())
    return {"ready":actual==wanted,"missing":sorted(wanted-actual),"unexpected":sorted(actual-wanted)}

def require_revisions(db,expected):
    status=revision_status(db,expected)
    if not status["ready"]: raise RuntimeError("Database migration revisions do not match deployment")
    return status

def validate_revisions(revisions,*,allow_empty=False):
    import re
    from itertools import islice
    if isinstance(revisions,str) or type(allow_empty) is not bool:raise ValueError("Invalid revision selection")
    rows=tuple(islice(revisions,101))
    if len(rows)>100 or (not rows and not allow_empty) or any(not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",v) for v in rows) or len(set(rows))!=len(rows):raise ValueError("Invalid revision selection")
    return tuple(sorted(rows))

def current_revisions(db):
    with db.engine.connect() as connection:
        return validate_revisions(MigrationContext.configure(connection).get_current_heads(),allow_empty=True)

def compare_revisions(expected,actual):
    a=set(validate_revisions(expected));b=set(validate_revisions(actual,allow_empty=True))
    return {"ready":a==b,"missing":sorted(a-b),"unexpected":sorted(b-a)}

def checked_revision_status(db,expected):
    expected=validate_revisions(expected)
    return compare_revisions(expected,current_revisions(db))

def revision_changes(previous,current):
    a,b=map(lambda r:set(validate_revisions(r,allow_empty=True)),(previous,current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def validate_targets(targets):
    if not isinstance(targets,dict) or not 1<=len(targets)<=50 or any(not isinstance(n,str) or not 1<=len(n)<=100 for n in targets):raise ValueError("Invalid database targets")
    return {n:(db,validate_revisions(expected)) for n,(db,expected) in targets.items()}

def fleet_status(targets):
    targets=validate_targets(targets);reports={}
    for name,(db,expected) in targets.items():
        try:reports[name]=checked_revision_status(db,expected)
        except Exception as error:reports[name]={"ready":False,"error_type":type(error).__name__}
    return reports

def unready_targets(reports):
    return tuple(sorted(n for n,r in reports.items() if r.get("ready") is not True))

def fleet_report(targets):
    reports=fleet_status(targets);unready=unready_targets(reports)
    return {"ready":not unready,"unready":unready,"databases":reports}

def require_fleet_ready(targets):
    report=fleet_report(targets)
    if not report["ready"]:raise RuntimeError("Migration fleet not ready")
    return report

def revision_rollout_policy(before,after):
    return {"before":validate_revisions(before,allow_empty=True),"after":validate_revisions(after)}

def revision_rollout_state(actual,policy):
    actual=validate_revisions(actual,allow_empty=True);policy=revision_rollout_policy(**policy)
    if actual==policy["after"]:return "complete"
    if actual==policy["before"]:return "pending"
    return "unexpected"

def revision_rollout_status(db,policy):
    actual=current_revisions(db)
    return {"actual":actual,"state":revision_rollout_state(actual,policy)}

def revision_rollout_require_start(db,policy):
    report=revision_rollout_status(db,policy)
    if report["state"] not in ("pending","complete"):raise RuntimeError("Unexpected starting revisions")
    return report

def revision_rollout_require_complete(db,policy):
    report=revision_rollout_status(db,policy)
    if report["state"]!="complete":raise RuntimeError("Migration rollout incomplete")
    return report

def revision_rollout_fleet(targets):
    if not isinstance(targets,dict) or not 1<=len(targets)<=50:raise ValueError("Invalid targets")
    results={}
    for name,(db,policy) in targets.items():
        if not isinstance(name,str) or not name:raise ValueError("Invalid target")
        try:results[name]=revision_rollout_status(db,policy)
        except Exception as error:results[name]={"state":"error","error_type":type(error).__name__}
    return results

def revision_rollout_summary(reports):
    states=("pending","complete","unexpected","error")
    if any(r.get("state") not in states for r in reports.values()):raise ValueError("Invalid report")
    return {state:tuple(sorted(k for k,v in reports.items() if v["state"]==state)) for state in states}

def revision_rollout_fleet_gate(targets):
    report=revision_rollout_summary(revision_rollout_fleet(targets))
    if not report["complete"] or any(report[k] for k in ("pending","unexpected","error")):raise RuntimeError("Fleet rollout incomplete")
    return report

def revision_rollout_progress(previous,current):
    if previous.keys()!=current.keys():raise ValueError("Target inventory changed")
    return {k:(previous[k]["state"],current[k]["state"]) for k in sorted(current) if previous[k]["state"]!=current[k]["state"]}

def revision_rollout_digest(policy):
    import json,hashlib
    return hashlib.sha256(json.dumps(revision_rollout_policy(**policy),sort_keys=True,separators=(",",":")).encode()).hexdigest()
