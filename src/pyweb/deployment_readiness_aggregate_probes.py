from time import monotonic
def run_probes(probes,*,max_probes=32,clock=monotonic):
    if type(max_probes) is not int or not 1<=max_probes<=100 or not 1<=len(probes)<=max_probes:raise ValueError("Invalid probe count")
    if any(not isinstance(name,str) or not name or not callable(check) for name,check in probes.items()):raise ValueError("Invalid probe")
    results={}
    for name,check in probes.items():
        start=clock()
        try:ready=check() is True
        except Exception:ready=False
        results[name]={"ready":ready,"seconds":max(0,clock()-start)}
    return {"ready":all(row["ready"] for row in results.values()),"probes":results}

def validate_probe_catalog(required,optional):
    import re,inspect
    if not isinstance(required,dict) or not required or not isinstance(optional,dict) or len(required)+len(optional)>32 or required.keys()&optional.keys():raise ValueError("Invalid probe catalog")
    for name,check in (*required.items(),*optional.items()):
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",name) or not callable(check) or inspect.iscoroutinefunction(check):raise ValueError("Invalid probe")
    return {**required,**optional}

def validate_latency_limit(seconds):
    import math
    if type(seconds) not in (float,int) or not math.isfinite(seconds) or not 0<seconds<=300:raise ValueError("Invalid latency threshold")
    return seconds

def evaluate_probe(check,*,clock=monotonic,max_seconds=5):
    import inspect,math
    validate_latency_limit(max_seconds)
    start=clock()
    try:
        value=check()
        if inspect.iscoroutine(value):value.close()
        ok=value is True
    except Exception:ok=False
    elapsed=clock()-start
    if not math.isfinite(elapsed) or elapsed<0:raise ValueError("Invalid probe clock")
    return {"ready":ok and elapsed<=max_seconds,"seconds":elapsed,"slow":elapsed>max_seconds}

def evaluate_catalog(required,optional=None,*,max_seconds=5,clock=monotonic):
    optional={} if optional is None else optional
    checks=validate_probe_catalog(required,optional);validate_latency_limit(max_seconds)
    rows={n:{**evaluate_probe(c,clock=clock,max_seconds=max_seconds),"required":n in required} for n,c in checks.items()}
    return {"ready":all(r["ready"] for r in rows.values() if r["required"]),"probes":rows}

def failed_required(report):
    return tuple(n for n,r in report["probes"].items() if r["required"] and not r["ready"])

def degraded_optional(report):
    return tuple(n for n,r in report["probes"].items() if not r["required"] and not r["ready"])

def slow_probes(report):
    return tuple(n for n,r in report["probes"].items() if r["slow"])

def readiness_summary(report):
    return {"ready":not failed_required(report),"required_failures":len(failed_required(report)),"optional_failures":len(degraded_optional(report)),"slow":len(slow_probes(report))}

def require_readiness(report):
    if failed_required(report):raise RuntimeError("Required readiness probe failed")
    return report

def public_readiness_response(report):
    from starlette.responses import JSONResponse
    ready=not failed_required(report)
    return JSONResponse({"status":"ok" if ready else "unavailable"},status_code=200 if ready else 503,headers={"Cache-Control":"no-store"})

def probe_names(report):
    return tuple(report['probes'])

def probe_required_names(report):
    return tuple(k for k,v in report['probes'].items() if v['required'])

def probe_optional_names(report):
    return tuple(k for k,v in report['probes'].items() if not v['required'])

def probe_latency_report(report):
    import math
    rows=report['probes']
    if any(type(v['seconds']) not in (int,float) or not math.isfinite(v['seconds']) or v['seconds']<0 for v in rows.values()): raise ValueError('Invalid latency')
    return {k:v['seconds'] for k,v in rows.items()}

def probe_total_seconds(report):
    import math
    return math.fsum(probe_latency_report(report).values())

def probe_slowest(report):
    rows=probe_latency_report(report)
    return min(rows,key=lambda k:(-rows[k],k)) if rows else None

def probe_latency_exceeded(report,maximum):
    maximum=validate_latency_limit(maximum)
    return tuple(k for k,v in probe_latency_report(report).items() if v>maximum)

def probe_require_latency(report,maximum,*,required_only=True):
    if type(required_only) is not bool: raise ValueError('Invalid policy')
    exceeded=probe_latency_exceeded(report,maximum);required=set(probe_required_names(report))
    if any(not required_only or k in required for k in exceeded): raise RuntimeError('Probe latency exceeded')
    return True

def probe_readiness_changes(previous,current):
    a,b=(v['probes'] for v in (previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]['ready']!=b[k]['ready']))}

def probe_diagnostics(report):
    return {**readiness_summary(report),'total_seconds':probe_total_seconds(report),'slowest':probe_slowest(report)}
