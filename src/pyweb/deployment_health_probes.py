import inspect
import re
from fastapi import APIRouter
from starlette.responses import JSONResponse
from sqlalchemy import text

def health_router(db,checks=None,*,expose_checks=True):
    if type(expose_checks) is not bool:
        raise ValueError("Invalid health detail policy")
    checks=dict(checks or {})
    if len(checks)>20 or "database" in checks or any(
        not isinstance(k,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",k)
        or not callable(v) or inspect.iscoroutinefunction(v) for k,v in checks.items()
    ):
        raise ValueError("Invalid health checks")
    def database():
        with db.transaction() as session:
            return session.execute(text("SELECT 1")).scalar()==1
    checks={"database":database,**checks}
    router=APIRouter()
    @router.get("/health/live",include_in_schema=False)
    def live(): return JSONResponse({"status":"ok"},headers={"Cache-Control":"no-store"})
    @router.get("/health/ready",include_in_schema=False)
    def ready():
        results={}
        for name,check in checks.items():
            try:
                value=check()
                if inspect.iscoroutine(value):value.close()
                results[name]="ok" if value is True else "unavailable"
            except Exception: results[name]="unavailable"
        ok=all(value=="ok" for value in results.values())
        body={"status":"ok" if ok else "unavailable"}
        if expose_checks:body["checks"]=results
        return JSONResponse(body,status_code=200 if ok else 503,headers={"Cache-Control":"no-store"})
    return router

def validate_health_path(path):
    if path not in ("/health/live","/health/ready"):raise ValueError("Unknown health endpoint")
    return path

def validate_health_body(body,*,detailed=False):
    if type(detailed) is not bool or not isinstance(body,dict) or body.get("status") not in ("ok","unavailable"):raise ValueError("Invalid health body")
    if set(body)!=( {"status","checks"} if detailed else {"status"}):raise ValueError("Unexpected health fields")
    if detailed:
        checks=body["checks"]
        if not isinstance(checks,dict) or not 1<=len(checks)<=21 or any(not isinstance(k,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",k) or v not in ("ok","unavailable") for k,v in checks.items()):raise ValueError("Invalid check details")
        if (body["status"]=="ok")!=all(v=="ok" for v in checks.values()):raise ValueError("Inconsistent status")
    return body

def expected_health_status(body,*,detailed=False):
    return 200 if validate_health_body(body,detailed=detailed)["status"]=="ok" else 503

def validate_health_headers(headers):
    if headers.get("cache-control","").strip().lower()!="no-store" or headers.get("content-type","").split(";")[0].strip().lower()!="application/json":raise ValueError("Invalid health response headers")
    return True

def inspect_health_response(response,*,detailed=False):
    from .http_json_body_strict import decode_strict_json
    validate_health_headers(response.headers)
    raw=response.content
    if len(raw)>16384:raise ValueError("Health response exceeds budget")
    body=validate_health_body(decode_strict_json(raw,max_bytes=16384,max_depth=4,max_nodes=100),detailed=detailed)
    if response.status_code!=expected_health_status(body,detailed=detailed):raise ValueError("Inconsistent health response")
    return body

def check_endpoint_streamed(client,path,*,detailed=False,max_bytes=16384,max_chunks=256):
    """Check a trusted HTTPX client's probe without unbounded response buffering."""
    from .http_json_body_strict import decode_strict_json
    from .http_response_stream_budget import bounded_chunks
    path=validate_health_path(path)
    if type(detailed) is not bool or path=="/health/live" and detailed:
        raise ValueError("Invalid health detail policy")
    if type(max_bytes) is not int or not 1<=max_bytes<=16384 or type(max_chunks) is not int or not 1<=max_chunks<=4096:
        raise ValueError("Invalid health response budget")
    with client.stream("GET",path,follow_redirects=False,headers={"Accept-Encoding":"identity"}) as response:
        validate_health_headers(response.headers)
        encodings=response.headers.get_list("content-encoding")
        if encodings and [v.strip().lower() for v in encodings]!=["identity"]:
            raise ValueError("Unsupported health encoding")
        lengths=response.headers.get_list("content-length")
        if len(lengths)>1 or lengths and (not lengths[0].isascii() or not lengths[0].isdecimal()
                or len(lengths[0])>10 or int(lengths[0])>max_bytes):
            raise ValueError("Invalid health content length")
        if lengths and "transfer-encoding" in response.headers:
            raise ValueError("Ambiguous health framing")
        chunks=iter((response.content,)) if response.is_stream_consumed else response.iter_raw()
        raw=b"".join(bounded_chunks(chunks,max_bytes=max_bytes,max_chunks=max_chunks))
        if lengths and len(raw)!=int(lengths[0]):raise ValueError("Health response length mismatch")
        body=validate_health_body(decode_strict_json(raw,max_bytes=max_bytes,max_depth=4,max_nodes=100),detailed=detailed)
        if response.status_code!=expected_health_status(body,detailed=detailed):
            raise ValueError("Inconsistent health response")
        return body


def check_endpoint(client,path,*,detailed=False):
    path=validate_health_path(path)
    if path=="/health/live" and detailed:raise ValueError("Liveness must not expose details")
    return inspect_health_response(client.get(path,follow_redirects=False),detailed=detailed)

def health_pair(client,*,detailed=False):
    live=check_endpoint(client,"/health/live")
    ready=check_endpoint(client,"/health/ready",detailed=detailed)
    return {"live":live["status"]=="ok","ready":ready["status"]=="ok"}

def require_healthy(client,*,detailed=False):
    report=health_pair(client,detailed=detailed)
    if not all(report.values()):raise RuntimeError("Application not ready")
    return report

def failed_checks(body):
    body=validate_health_body(body,detailed=True)
    return tuple(sorted(k for k,v in body["checks"].items() if v=="unavailable"))

def health_regression(previous,current):
    a,b=map(lambda r:validate_health_body(r,detailed=True),(previous,current))
    return {"new_failures":tuple(sorted(set(failed_checks(b))-set(failed_checks(a)))),"recovered":tuple(sorted(set(failed_checks(a))-set(failed_checks(b)))),"changed_inventory":tuple(sorted(a["checks"].keys()^b["checks"].keys()))}

def health_check_names(body):
    return tuple(sorted(validate_health_body(body,detailed=True)["checks"]))

def health_check_state(body,name):
    return validate_health_body(body,detailed=True)["checks"][name]

def health_require_checks(body,names):
    checks=validate_health_body(body,detailed=True)["checks"]
    if any(checks.get(name)!="ok" for name in names): raise RuntimeError("dependency unavailable")
    return True

def health_select_checks(body,names):
    checks=validate_health_body(body,detailed=True)["checks"]
    selected={name:checks[name] for name in names}
    if not selected: raise ValueError("empty selection")
    return {"status":"ok" if all(v=="ok" for v in selected.values()) else "unavailable","checks":selected}

def health_sample_summary(samples,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("invalid limit")
    rows=list(islice(samples,maximum+1))
    if len(rows)>maximum: raise ValueError("sample budget exceeded")
    ready=sum(validate_health_body(row,detailed=True)["status"]=="ok" for row in rows)
    return {"count":len(rows),"ready":ready,"unavailable":len(rows)-ready}

def health_sample_ratio(samples):
    report=health_sample_summary(samples)
    return report["ready"]/report["count"] if report["count"] else None

def health_sample_require(samples,*,minimum=1,target=1.0):
    if type(minimum) is not int or minimum<1 or type(target) not in (float,int) or not 0<=target<=1: raise ValueError("invalid policy")
    report=health_sample_summary(samples)
    if report["count"]<minimum or report["ready"]/report["count"]<target: raise RuntimeError("readiness objective not met")
    return report

def health_collect(client,*,count=3):
    if type(count) is not int or not 1<=count<=100: raise ValueError("invalid count")
    return tuple(check_endpoint(client,"/health/ready",detailed=True) for _ in range(count))

def health_dependency_failures(samples):
    from collections import Counter
    from itertools import islice
    rows=list(islice(samples,101))
    if len(rows)>100: raise ValueError("sample budget exceeded")
    return dict(Counter(name for row in rows for name in failed_checks(row)))

def health_probe_report(client,*,count=3):
    samples=health_collect(client,count=count)
    return {**health_sample_summary(samples),"failures":health_dependency_failures(samples)}
