from fastapi import APIRouter,HTTPException,Request
from starlette.responses import JSONResponse,Response
import json,re,math

def _catalog_body(values,maximum):
    if not isinstance(values,dict) or len(values)>10000 or any(not isinstance(k,str) or not 1<=len(k)<=256 or k in ("__proto__","constructor","prototype") or not isinstance(v,str) for k,v in values.items()):
        raise ValueError("Invalid catalog")
    try:body=json.dumps(values,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
    except UnicodeError:raise ValueError("Invalid catalog encoding") from None
    if len(body)>maximum:raise ValueError("Catalog exceeds budget")
    return body

def catalog_router(catalogs,*,max_bytes=262144,max_total_bytes=16777216,maximum=1000,cache_seconds=60):
    if any(type(v) is not int or v<1 for v in (max_bytes,max_total_bytes,maximum)) or maximum>10000 or max_bytes>1048576 or max_total_bytes>16777216 or type(cache_seconds) is not int or not 0<=cache_seconds<=86400:
        raise ValueError("Invalid catalog policy")
    if not isinstance(catalogs,dict) or len(catalogs)>maximum:raise ValueError("Invalid locale inventory")
    snapshots={};total=0
    for locale,values in catalogs.items():
        if not isinstance(locale,str) or not re.fullmatch(r"[A-Za-z0-9]{1,8}(?:[-_][A-Za-z0-9]{1,8}){0,7}",locale) or not isinstance(values,dict):raise ValueError("Invalid catalog")
        body=_catalog_body(values,max_bytes)
        total+=len(body)
        if total>max_total_bytes:raise ValueError("Aggregate catalog budget exceeded")
        snapshots[locale]=body
    router=APIRouter(prefix="/frontend/locales")
    @router.api_route("/{locale}",methods=["GET","HEAD"])
    def get(locale:str,request:Request):
        if locale not in snapshots:raise HTTPException(404,"Unknown locale",headers={"Cache-Control":"no-store"})
        body=snapshots[locale]
        return Response(body if request.method=="GET" else b"",media_type="application/json",headers={"Content-Length":str(len(body)),"Content-Language":locale.replace("_","-"),"Cache-Control":f"public, max-age={cache_seconds}","X-Content-Type-Options":"nosniff"})
    return router

def validate_locale(locale):
    import re
    if not isinstance(locale,str) or not re.fullmatch(r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-[A-Z]{2}|-[0-9]{3})?",locale):raise ValueError("Invalid locale")
    return locale

def validate_catalog(values,*,max_bytes=262144):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid catalog budget")
    return json.loads(_catalog_body(values,max_bytes))

def catalog_inventory(catalogs,*,max_bytes=262144):
    if not isinstance(catalogs,dict) or not 1<=len(catalogs)<=50:raise ValueError("Invalid catalog inventory")
    return {validate_locale(k):validate_catalog(v,max_bytes=max_bytes) for k,v in catalogs.items()}

def catalog_gaps(catalogs,default):
    rows=catalog_inventory(catalogs);base=rows[validate_locale(default)]
    return {k:{"missing":tuple(sorted(base.keys()-v.keys())),"extra":tuple(sorted(v.keys()-base.keys()))} for k,v in rows.items()}

def require_catalog_parity(catalogs,default):
    gaps=catalog_gaps(catalogs,default)
    if any(r["missing"] or r["extra"] for r in gaps.values()):raise ValueError("Catalog key mismatch")
    return gaps

def resolve_catalog(catalogs,locale,*,default):
    rows=catalog_inventory(catalogs);validate_locale(locale);base=rows[validate_locale(default)]
    if locale not in rows:raise KeyError(locale)
    return {**base,**rows[locale]}

def catalog_digest(values):
    import hashlib
    raw=json.dumps(validate_catalog(values),ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(raw).hexdigest()

def catalog_changes(previous,current):
    a,b=map(validate_catalog,(previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def versioned_catalog_router(catalogs,*,default,cache_seconds=60,max_total_bytes=16777216):
    if type(cache_seconds) is not int or not 0<=cache_seconds<=86400 or type(max_total_bytes) is not int or not 1<=max_total_bytes<=16777216:
        raise ValueError("Invalid catalog delivery policy")
    from fastapi import Request
    from starlette.responses import Response
    from .http_conditional import strong_etag,conditional_scope,conditional_status
    rows=catalog_inventory(catalogs);base=rows[validate_locale(default)]
    snapshots={k:validate_catalog({**base,**v}) for k,v in rows.items()}
    bodies={k:json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8") for k,v in snapshots.items()}
    if sum(map(len,bodies.values()))>max_total_bytes:raise ValueError("Aggregate catalog budget exceeded")
    versions={k:strong_etag(v) for k,v in bodies.items()}
    router=APIRouter(prefix="/frontend/locales")

    @router.api_route("/{locale}",methods=["GET","HEAD"])
    def get(locale:str,request:Request):
        if locale not in snapshots:raise HTTPException(404,"Unknown locale",headers={"Cache-Control":"no-store"})
        headers={"Cache-Control":f"public, max-age={cache_seconds}","ETag":versions[locale],"X-Content-Type-Options":"nosniff","Content-Language":locale}
        try:status=conditional_status(request.method,conditional_scope(request.scope),versions[locale])
        except ValueError:raise HTTPException(400,"Invalid conditional request",headers={"Cache-Control":"no-store"}) from None
        if status==200:headers["Content-Length"]=str(len(bodies[locale]))
        if status==412:headers["Cache-Control"]="no-store"
        return Response(bodies[locale] if status==200 and request.method=="GET" else b"",status_code=status,headers=headers,media_type="application/json")
    return router

def release_report(catalogs,default):
    rows=catalog_inventory(catalogs)
    return {"locales":tuple(sorted(rows)),"gaps":catalog_gaps(rows,default),"versions":{k:catalog_digest(v) for k,v in rows.items()}}

def translation_fields(message):
    from string import Formatter
    if not isinstance(message,str):raise TypeError("Expected translation")
    names=[]
    for _,field,spec,conversion in Formatter().parse(message):
        if field is None:continue
        if not field.isidentifier() or spec or conversion:raise ValueError("Unsupported translation placeholder")
        names.append(field)
    return tuple(sorted(set(names)))

def catalog_placeholder_inventory(values):
    return {k:translation_fields(v) for k,v in validate_catalog(values).items()}

def catalog_placeholder_changes(previous,current):
    a,b=map(catalog_placeholder_inventory,(previous,current))
    return {k:{"expected":a[k],"actual":b[k]} for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]}

def catalog_placeholder_report(catalogs,default):
    rows=catalog_inventory(catalogs);base=rows[validate_locale(default)]
    return {k:catalog_placeholder_changes(base,v) for k,v in rows.items()}

def require_placeholder_parity(catalogs,default):
    report=catalog_placeholder_report(catalogs,default)
    if any(report.values()):raise ValueError("Translation placeholder mismatch")
    return report

def render_translation(values,key,parameters):
    message=validate_catalog(values)[key]
    if not isinstance(parameters,dict) or set(parameters)!=set(translation_fields(message)) or any(type(v) not in (str,int,float,bool) for v in parameters.values()):raise ValueError("Invalid translation parameters")
    from string import Formatter
    chunks=[];total=0
    for literal,field,_,_ in Formatter().parse(message):
        value="" if field is None else parameters[field]
        if type(value) is float and not math.isfinite(value):raise ValueError("Invalid translation parameter")
        if type(value) is int and value.bit_length()>4096:raise ValueError("Invalid translation parameter")
        if type(value) is str and len(value)>262144:raise ValueError("Translation exceeds budget")
        for chunk in (literal,str(value)):
            try:total+=len(chunk.encode("utf-8"))
            except UnicodeError:raise ValueError("Invalid translation encoding") from None
            if total>262144:raise ValueError("Translation exceeds budget")
            chunks.append(chunk)
    return "".join(chunks)

def translate_locale(catalogs,locale,key,parameters,*,default):
    require_placeholder_parity(catalogs,default)
    return render_translation(resolve_catalog(catalogs,locale,default=default),key,parameters)

def catalog_fallback_keys(catalogs,locale,*,default):
    rows=catalog_inventory(catalogs)
    return tuple(sorted(rows[validate_locale(default)].keys()-rows[validate_locale(locale)].keys()))

def catalog_coverage_report(catalogs,default):
    rows=catalog_inventory(catalogs);base=rows[validate_locale(default)]
    return {k:{"translated":len(base.keys()&v.keys()),"total":len(base),"missing":tuple(sorted(base.keys()-v.keys()))} for k,v in rows.items()}

def catalog_translation_gate(catalogs,default,*,minimum_percent=100):
    if type(minimum_percent) is not int or not 0<=minimum_percent<=100:raise ValueError("Invalid coverage target")
    require_placeholder_parity(catalogs,default);report=catalog_coverage_report(catalogs,default)
    if any(v["translated"]*100<v["total"]*minimum_percent for v in report.values()):raise ValueError("Translation coverage insufficient")
    return report
