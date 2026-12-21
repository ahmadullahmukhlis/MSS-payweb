from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from itertools import islice

def check_connections(registry,*,names,required=None,optional=()):
    def inventory(items,*,allow_empty=False):
        if isinstance(items,(str,bytes)):raise ValueError("Expected connection inventory")
        try: rows=tuple(islice(items,33))
        except TypeError as exc:raise ValueError("Invalid connection inventory") from exc
        if not (0 if allow_empty else 1)<=len(rows)<=32 or any(not isinstance(n,str) or not n.strip() or not n.isprintable() or len(n)>128 for n in rows) or len(set(rows))!=len(rows):
            raise ValueError("Invalid connection list")
        return rows
    names=inventory(names)
    optional=inventory(optional,allow_empty=True)
    if not set(optional)<=set(names):raise ValueError("Unknown optional connection")
    if required is not None and optional:raise ValueError("Choose required or optional connections")
    mandatory=tuple(n for n in names if n not in optional) if required is None else inventory(required)
    if not set(mandatory)<=set(names):raise ValueError("Unknown required connection")
    result={}
    for name in names:
        try:
            with registry.connection(name).engine.connect() as conn:conn.execute(text("SELECT 1"))
        except (SQLAlchemyError,KeyError):result[name]=False
        else:result[name]=True
    return {"ready":all(result[n] for n in mandatory),"connections":result}

def connection_names(names,*,allow_empty=False):
    if isinstance(names,(str,bytes)) or type(allow_empty) is not bool: raise ValueError("Invalid names")
    rows=tuple(islice(names,33))
    if not (0 if allow_empty else 1)<=len(rows)<=32 or any(not isinstance(k,str) or not k.strip() or not k.isprintable() or len(k)>128 for k in rows) or len(set(rows))!=len(rows): raise ValueError("Invalid names")
    return rows

def readiness_policy(names,*,optional=()):
    rows=connection_names(names);optional=connection_names(optional,allow_empty=True)
    if not set(optional)<=set(rows): raise ValueError("Unknown optional connection")
    return {"names":rows,"required":tuple(k for k in rows if k not in optional),"optional":optional}

def probe_connection(registry,name,*,clock=None):
    import time,math
    connection_names([name])
    clock=time.perf_counter if clock is None else clock
    if not callable(clock): raise TypeError("Expected clock")
    start=clock()
    try:
        with registry.connection(name).engine.connect() as conn: conn.execute(text("SELECT 1"))
    except (SQLAlchemyError,KeyError): ok=False
    else: ok=True
    elapsed=(clock()-start)*1000
    if not math.isfinite(elapsed) or elapsed<0: raise ValueError("Invalid clock")
    return {"ready":ok,"elapsed_ms":elapsed}

def probe_connections(registry,names,*,clock=None):
    return {k:probe_connection(registry,k,clock=clock) for k in connection_names(names)}

def readiness_thresholds(policy,thresholds):
    import math
    if not isinstance(thresholds,dict) or not set(thresholds)<=set(policy["names"]) or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in thresholds.values()): raise ValueError("Invalid latency thresholds")
    return dict(thresholds)

def readiness_evaluate(policy,probes,thresholds=None):
    limits=readiness_thresholds(policy,thresholds or {})
    if not isinstance(probes,dict) or set(probes)!=set(policy["names"]): raise ValueError("Incomplete probes")
    import math
    if any(not isinstance(v,dict) or type(v.get("ready")) is not bool or type(v.get("elapsed_ms")) not in (int,float) or not math.isfinite(v["elapsed_ms"]) or v["elapsed_ms"]<0 for v in probes.values()): raise ValueError("Invalid probe")
    result={k:{**v,"ready":v["ready"] and (k not in limits or v["elapsed_ms"]<=limits[k])} for k,v in probes.items()}
    return {"ready":all(result[k]["ready"] for k in policy["required"]),"connections":result}

def readiness_probe_report(registry,names,*,optional=(),thresholds=None,clock=None):
    policy=readiness_policy(names,optional=optional)
    readiness_thresholds(policy,thresholds or {})
    return readiness_evaluate(policy,probe_connections(registry,policy["names"],clock=clock),thresholds)

def readiness_unavailable(report):
    return tuple(k for k,v in report["connections"].items() if v["ready"] is False)

def readiness_require(report):
    if report.get("ready") is not True: raise RuntimeError("Required database unavailable")
    return report

def readiness_response(report):
    from starlette.responses import JSONResponse
    return JSONResponse({"ready":report["ready"],"unavailable":list(readiness_unavailable(report))},status_code=200 if report["ready"] else 503)
