from sqlalchemy import inspect,MetaData,Table,select
def verify_revisions(db,expected,*,table_name="alembic_version",schema=None):
    wanted=validate_revisions(expected)
    if not wanted:raise ValueError("Expected revisions required")
    actual=deployed_revisions(db,table_name=table_name,schema=schema)
    if set(actual)!=wanted:raise RuntimeError("Deployed migration revisions differ")
    return list(actual)

def validate_revisions(revisions):
    if not isinstance(revisions,(tuple,list,set,frozenset)) or len(revisions)>1000 or any(not isinstance(v,str) or not 1<=len(v)<=255 or not v.isprintable() or not v.strip() for v in revisions):raise ValueError("Invalid revision selection")
    return frozenset(revisions)

def deployed_revisions(db,*,table_name="alembic_version",schema=None,limit=1000):
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Invalid revision limit")
    if not isinstance(table_name,str) or not 1<=len(table_name)<=255 or not table_name.isprintable() or not table_name.strip() or schema is not None and (not isinstance(schema,str) or not 1<=len(schema)<=255 or not schema.isprintable() or not schema.strip()):raise ValueError("Invalid version table location")
    with db.engine.connect() as conn:
        if not inspect(conn).has_table(table_name,schema=schema):raise RuntimeError("Migration version table missing")
        table=Table(table_name,MetaData(),schema=schema,autoload_with=conn)
        if "version_num" not in table.c:raise RuntimeError("Invalid version table")
        result=conn.scalars(select(table.c.version_num).limit(limit+1))
        try:rows=list(result)
        finally:result.close()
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

def revision_count(db,**options):
    return len(deployed_revisions(db,**options))

def revision_present(db,revision,**options):
    wanted=validate_revisions([revision])
    return wanted<=set(deployed_revisions(db,**options))

def revision_coverage(expected,actual):
    from fractions import Fraction
    wanted,found=map(validate_revisions,(expected,actual))
    return Fraction(len(wanted&found),len(wanted)) if wanted else None

def revision_require_subset(expected,actual):
    if missing_revisions(expected,actual): raise RuntimeError('Required revision missing')
    return tuple(sorted(validate_revisions(actual)))

def revision_disjoint(left,right):
    return validate_revisions(left).isdisjoint(validate_revisions(right))

def revision_document(revisions):
    return {'revisions':sorted(validate_revisions(revisions))}

def revision_from_document(document):
    if not isinstance(document,dict) or set(document)!={'revisions'} or not isinstance(document['revisions'],list): raise ValueError('Invalid document')
    rows=document['revisions'];validated=validate_revisions(rows)
    if len(rows)!=len(validated): raise ValueError('Duplicate revision')
    return tuple(sorted(validated))

def revision_snapshot(db,**options):
    return revision_document(deployed_revisions(db,**options))

def revision_require_single(db,**options):
    rows=deployed_revisions(db,**options)
    if len(rows)!=1: raise RuntimeError('Expected one deployed revision')
    return rows[0]

def revision_batch_report(databases,expected):
    if not isinstance(databases,dict) or len(databases)>100 or not isinstance(expected,dict) or databases.keys()!=expected.keys(): raise ValueError('Invalid database inventory')
    for value in expected.values():
        if not validate_revisions(value): raise ValueError('Expected revisions required')
    return {k:revision_report(v,expected[k]) for k,v in databases.items()}

def revision_fleet_policy(expected,*,optional=()):
    if not isinstance(expected,dict) or not 1<=len(expected)<=100 or any(not isinstance(k,str) or not k for k in expected):raise ValueError("Invalid expected database revisions")
    if not isinstance(optional,(tuple,list)) or len(optional)>100 or any(not isinstance(k,str) or k not in expected for k in optional):raise ValueError("Invalid optional databases")
    rows={k:tuple(sorted(validate_revisions(v))) for k,v in expected.items()}
    if any(not v for v in rows.values()):raise ValueError("Expected revisions required")
    return {"expected":rows,"optional":tuple(dict.fromkeys(optional))}

def revision_fleet_probe(databases,policy):
    policy=revision_fleet_policy(**policy)
    if not isinstance(databases,dict) or databases.keys()!=policy["expected"].keys():raise ValueError("Database inventory mismatch")
    rows={}
    for name,db in databases.items():
        try:rows[name]=revision_report(db,policy["expected"][name])
        except Exception as exc:rows[name]={"matches":False,"error":type(exc).__name__}
    return rows

def revision_fleet_evaluate(policy,reports):
    policy=revision_fleet_policy(**policy)
    if not isinstance(reports,dict) or reports.keys()!=policy["expected"].keys() or any(not isinstance(v,dict) or type(v.get("matches")) is not bool for v in reports.values()):raise ValueError("Report inventory mismatch")
    failed=tuple(k for k,v in reports.items() if v.get("matches") is not True)
    return {"ready":all(k in policy["optional"] for k in failed),"failed":failed,"reports":reports}

def revision_fleet_report(databases,policy):
    return revision_fleet_evaluate(policy,revision_fleet_probe(databases,policy))

def revision_fleet_require(databases,policy):
    report=revision_fleet_report(databases,policy)
    if not report["ready"]:raise RuntimeError("Migration release gate failed")
    return report

def revision_fleet_health(report):
    return {"ready":report["ready"],"failed":list(report["failed"])}

def revision_fleet_response(report):
    from starlette.responses import JSONResponse
    return JSONResponse(revision_fleet_health(report),status_code=200 if report["ready"] else 503)

def revision_fleet_endpoint(databases,policy):
    policy=revision_fleet_policy(**policy)
    def endpoint():return revision_fleet_response(revision_fleet_report(databases,policy))
    return endpoint

def revision_fleet_changes(previous,current):
    a,b=revision_fleet_policy(**previous),revision_fleet_policy(**current)
    return {"added":tuple(k for k in b["expected"] if k not in a["expected"]),"removed":tuple(k for k in a["expected"] if k not in b["expected"]),"changed":tuple(k for k in a["expected"] if k in b["expected"] and a["expected"][k]!=b["expected"][k]),"optional_changed":a["optional"]!=b["optional"]}

def revision_fleet_startup(databases,policy,callback):
    from .orm_tools import sync_call
    if not callable(callback):raise TypeError("Expected startup callback")
    report=revision_fleet_require(databases,policy)
    return sync_call(callback,report)

def revision_digest(revisions):
    import hashlib,json
    return hashlib.sha256(json.dumps(sorted(validate_revisions(revisions)),separators=(",",":")).encode()).hexdigest()

def revision_policy_digest(policy):
    import hashlib,json
    p=revision_fleet_policy(**policy)
    p["optional"]=sorted(p["optional"])
    return hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def revision_policy_require_digest(policy,digest):
    import hmac,re
    if not isinstance(digest,str) or not re.fullmatch(r"[0-9a-f]{64}",digest) or not hmac.compare_digest(revision_policy_digest(policy),digest):raise ValueError("Policy digest mismatch")
    return revision_fleet_policy(**policy)

def revision_policy_checkpoint(policy):
    return {"policy":revision_fleet_policy(**policy),"digest":revision_policy_digest(policy)}

def revision_checkpoint_restore(checkpoint):
    if not isinstance(checkpoint,dict) or set(checkpoint)!={"policy","digest"}: raise ValueError("Invalid checkpoint")
    return revision_policy_require_digest(checkpoint["policy"],checkpoint["digest"])

def revision_rollout_select(policy,names):
    p=revision_fleet_policy(**policy)
    if not isinstance(names,(list,tuple)) or not names or len(names)>100 or any(not isinstance(n,str) or n not in p["expected"] for n in names) or len(set(names))!=len(names): raise ValueError("Invalid database selection")
    return revision_fleet_policy({n:p["expected"][n] for n in names},optional=[n for n in names if n in p["optional"]])

def revision_rollout_batches(policy,*,size=10):
    p=revision_fleet_policy(**policy)
    if type(size) is not int or not 1<=size<=100: raise ValueError("Invalid batch size")
    names=tuple(p["expected"])
    return tuple(revision_rollout_select(p,names[i:i+size]) for i in range(0,len(names),size))

def revision_report_validate(expected,report):
    if not isinstance(report,dict) or "actual" not in report: raise ValueError("Invalid report")
    canonical=revision_summary(expected,report["actual"])
    if report!=canonical: raise ValueError("Inconsistent report")
    return canonical

def revision_verified_fleet(policy,reports):
    p=revision_fleet_policy(**policy)
    if not isinstance(reports,dict) or reports.keys()!=p["expected"].keys(): raise ValueError("Report inventory mismatch")
    return revision_fleet_evaluate(p,{k:revision_report_validate(p["expected"][k],v) for k,v in reports.items()})

def revision_rollout_admit(policy,reports,digest):
    p=revision_policy_require_digest(policy,digest)
    result=revision_verified_fleet(p,reports)
    if not result["ready"]: raise RuntimeError("Migration rollout blocked")
    return result

def revision_fleet_convergence(databases,target,*,previous,optional=()):
    """Distinguish databases at target heads, previous heads, or divergent heads."""
    policy=revision_fleet_policy(target,optional=optional)
    before=revision_fleet_policy(previous)
    if before["expected"].keys()!=policy["expected"].keys():raise ValueError("Baseline inventory mismatch")
    reports=revision_fleet_probe(databases,policy)
    states={}
    for name,report in reports.items():
        if "error" in report:states[name]="unavailable"
        elif report["matches"]:states[name]="target"
        elif revision_matches(before["expected"][name],report["actual"]):states[name]="previous"
        else:states[name]="divergent"
    blocked=tuple(name for name,state in states.items() if state in ("unavailable","divergent") and name not in policy["optional"])
    remaining=tuple(name for name,state in states.items() if state!="target")
    return {"states":states,"blocked":blocked,"remaining":remaining,"ready":not blocked,"complete":not remaining}
