"""Canonical request fingerprints for application idempotency stores."""
import hashlib
import json
from math import isfinite

def _json(value,depth=0):
    if depth>64:raise ValueError("Fingerprint nesting exceeded")
    if isinstance(value,dict):
        for k,v in value.items():
            if not isinstance(k,str):raise ValueError("Expected string JSON keys")
            _json(v,depth+1)
    elif isinstance(value,list):
        for item in value:_json(item,depth+1)
    elif value is not None and type(value) not in (str,int,float,bool):raise ValueError("Expected JSON value")
    elif type(value) is float and not isfinite(value):raise ValueError("Nonfinite JSON value")

def fingerprint(method,path,body,*,principal,query=None):
    if not isinstance(method,str) or method.upper() not in {"POST","PUT","PATCH","DELETE"}:raise ValueError("Unsupported method")
    if not isinstance(path,str) or not path.startswith("/") or len(path)>4096 or any(ord(c)<32 or ord(c)==127 for c in path):raise ValueError("Invalid path")
    if not isinstance(principal,str) or not principal or len(principal)>512 or any(ord(c)<32 or ord(c)==127 for c in principal):raise ValueError("Invalid principal")
    if query is not None and (not isinstance(query,str) or len(query)>8192 or any(ord(c)<32 or ord(c)==127 for c in query)):raise ValueError("Invalid query")
    _json(body)
    envelope=[principal,method.upper(),path,body]
    if query is not None:envelope.append(query)
    raw=json.dumps(envelope,sort_keys=True,allow_nan=False,separators=(",",":"),ensure_ascii=False).encode()
    if len(raw)>1048576:raise ValueError("Request exceeds fingerprint limit")
    return hashlib.sha256(raw).hexdigest()

def validate_key(key):
    import re
    if not isinstance(key,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}",key):raise ValueError("Invalid idempotency key")
    return key

def validate_digest(value):
    import re
    if not isinstance(value,str) or not re.fullmatch(r"[a-f0-9]{64}",value):raise ValueError("Invalid fingerprint")
    return value

def matches_fingerprint(left,right):
    import hmac
    return hmac.compare_digest(validate_digest(left),validate_digest(right))

def scoped_key(principal,key,namespace="default"):
    if not isinstance(principal,str) or not 1<=len(principal)<=512 or not isinstance(namespace,str) or not 1<=len(namespace)<=128:raise ValueError("Invalid key scope")
    return "idempotency:"+hashlib.sha256(json.dumps([namespace,principal,validate_key(key)],separators=(",",":")).encode()).hexdigest()

def body_digest(body,maximum=1048576):
    if not isinstance(body,bytes) or type(maximum) is not int or maximum<0 or len(body)>maximum:raise ValueError("Invalid body budget")
    return hashlib.sha256(body).hexdigest()

def binary_fingerprint(method,path,body,*,principal,media_type="application/octet-stream"):
    if not isinstance(media_type,str) or not 1<=len(media_type)<=256 or any(ord(c)<32 or ord(c)==127 for c in media_type):raise ValueError("Invalid content type")
    return fingerprint(method,path,{"body_sha256":body_digest(body),"media_type":media_type},principal=principal)

def query_fingerprint(method,path,body,*,principal,query):
    if not isinstance(query,(list,tuple)) or len(query)>100 or any(not isinstance(pair,(tuple,list)) or len(pair)!=2 or any(not isinstance(v,str) for v in pair) for pair in query):raise ValueError("Invalid query pairs")
    return fingerprint(method,path,{"query":[list(pair) for pair in query],"body":body},principal=principal)

def request_envelope(method,path,body,*,principal,key,namespace="default"):
    return {"key":scoped_key(principal,key,namespace),"fingerprint":fingerprint(method,path,body,principal=principal)}

def compare_envelopes(stored,current):
    if stored["key"]!=current["key"]:return "different_key"
    return "match" if matches_fingerprint(stored["fingerprint"],current["fingerprint"]) else "conflict"

def require_single_key(values):
    if not isinstance(values,(list,tuple)) or len(values)!=1:raise ValueError("Expected one idempotency key")
    return validate_key(values[0])

def idempotency_key_from_scope(scope):
    from itertools import islice
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    return require_single_key([v.decode("ascii") for k,v in rows if k.lower()==b"idempotency-key"])

def idempotency_key_header(key):
    return {"Idempotency-Key":validate_key(key)}

def idempotency_new_key():
    from uuid import uuid4
    return uuid4().hex

def envelope_validate(value):
    import re
    if not isinstance(value,dict) or set(value)!={"key","fingerprint"} or not isinstance(value["key"],str) or not re.fullmatch(r"idempotency:[a-f0-9]{64}",value["key"]): raise ValueError("Invalid envelope")
    validate_digest(value["fingerprint"])
    return dict(value)

def envelope_with_query(method,path,body,*,principal,key,query,namespace="default"):
    return {"key":scoped_key(principal,key,namespace),"fingerprint":query_fingerprint(method,path,body,principal=principal,query=query)}

def envelope_binary(method,path,body,*,principal,key,namespace="default",media_type="application/octet-stream"):
    return {"key":scoped_key(principal,key,namespace),"fingerprint":binary_fingerprint(method,path,body,principal=principal,media_type=media_type)}

def envelope_decision(stored,current):
    current=envelope_validate(current)
    if stored is None: return "new"
    return compare_envelopes(envelope_validate(stored),current)

def envelope_require_replay(stored,current):
    from fastapi import HTTPException
    state=envelope_decision(stored,current)
    if state=="conflict": raise HTTPException(409,"Idempotency key conflict")
    if state=="different_key": raise ValueError("Different idempotency key")
    return state=="match"

def envelope_from_request(request,body,*,principal,namespace="default"):
    key=idempotency_key_from_scope(request.scope)
    return envelope_with_query(request.method,request.url.path,body,principal=principal,key=key,query=list(request.query_params.multi_items()),namespace=namespace)

def idempotency_replay_headers(response,*,replayed):
    if type(replayed) is not bool: raise ValueError("Invalid replay flag")
    response.headers["Idempotency-Replayed"]="true" if replayed else "false"
    return response

def fingerprint_v2(method,path,body,*,principal,kind='json',query=''):
    if kind not in ('json','binary'): raise ValueError('Invalid representation kind')
    return fingerprint(method,path,{'version':2,'kind':kind,'body':body},principal=principal,query=query)

def binary_fingerprint_v2(method,path,body,*,principal,media_type='application/octet-stream',query=''):
    from .http_media_type_validation import media_type as normalize
    kind=normalize(media_type)
    return fingerprint_v2(method,path,{'sha256':body_digest(body),'media_type':kind},principal=principal,kind='binary',query=query)

def scoped_key_v2(principal,key,namespace='default'):
    if not isinstance(namespace,str) or not 1<=len(namespace)<=128 or any(ord(c)<32 or ord(c)==127 for c in namespace) or not isinstance(principal,str) or not 1<=len(principal)<=512 or any(ord(c)<32 or ord(c)==127 for c in principal): raise ValueError('Invalid scope')
    return 'idempotency:v2:'+hashlib.sha256(json.dumps(['pyweb:idempotency:v2',namespace,principal,validate_key(key)],separators=(',',':')).encode()).hexdigest()

def envelope_v2(method,path,body,*,principal,key,namespace='default',query=''):
    return {'key':scoped_key_v2(principal,key,namespace),'fingerprint':fingerprint_v2(method,path,body,principal=principal,query=query)}

def envelope_binary_v2(method,path,body,*,principal,key,namespace='default',query='',media_type='application/octet-stream'):
    return {'key':scoped_key_v2(principal,key,namespace),'fingerprint':binary_fingerprint_v2(method,path,body,principal=principal,media_type=media_type,query=query)}

def envelope_validate_v2(value):
    import re
    if not isinstance(value,dict) or set(value)!={'key','fingerprint'} or not isinstance(value['key'],str) or not re.fullmatch(r'idempotency:v2:[a-f0-9]{64}',value['key']): raise ValueError('Invalid v2 envelope')
    validate_digest(value['fingerprint']);return dict(value)

def envelope_decision_v2(stored,current):
    current=envelope_validate_v2(current)
    return 'new' if stored is None else compare_envelopes(envelope_validate_v2(stored),current)

def envelope_require_replay_v2(stored,current):
    from fastapi import HTTPException
    state=envelope_decision_v2(stored,current)
    if state=='conflict': raise HTTPException(409,'Idempotency key conflict')
    if state=='different_key': raise ValueError('Different key')
    return state=='match'

def scope_query_string(scope):
    raw=scope.get('query_string',b'')
    if not isinstance(raw,bytes) or len(raw)>8192: raise ValueError('Invalid raw query')
    try: return raw.decode('ascii')
    except UnicodeError: raise ValueError('Invalid raw query') from None

def envelope_from_request_v2(request,body,*,principal,namespace='default'):
    key=idempotency_key_from_scope(request.scope);path=request.scope.get('raw_path')
    if path is None: path=request.url.path
    elif isinstance(path,bytes): path=path.decode('ascii')
    else: raise ValueError('Invalid raw path')
    return envelope_v2(request.method,path,body,principal=principal,key=key,namespace=namespace,query=scope_query_string(request.scope))

def idempotency_snapshot(status,body,headers=None,*,maximum=1048576):
    if type(status) is not int or not 200<=status<=299 or not isinstance(body,bytes) or type(maximum) is not int or not 0<=len(body)<=maximum:raise ValueError("Invalid replay snapshot")
    if status in (204,205) and body:raise ValueError("Response status forbids body")
    headers={} if headers is None else headers
    allowed={"content-type","location","etag"}
    if not isinstance(headers,dict) or any(not isinstance(k,str) or k.lower() not in allowed or not isinstance(v,str) or any(ord(c)<32 or ord(c)>126 for c in v) for k,v in headers.items()):raise ValueError("Unsafe replay header")
    if len({k.lower() for k in headers})!=len(headers):raise ValueError("Duplicate replay header")
    if any(len(v)>8192 for v in headers.values()):raise ValueError("Replay header exceeds budget")
    return {"status":status,"body":body,"headers":{k.lower():v for k,v in headers.items()}}

def idempotency_snapshot_document(snapshot):
    import base64
    row=idempotency_snapshot(**snapshot)
    return {**row,"body":base64.b64encode(row["body"]).decode("ascii")}

def idempotency_snapshot_load(document):
    import base64
    if not isinstance(document,dict) or set(document)!={"status","body","headers"} or not isinstance(document["body"],str) or len(document["body"])>1400000:raise ValueError("Invalid document")
    return idempotency_snapshot(document["status"],base64.b64decode(document["body"],validate=True),document["headers"])

def idempotency_snapshot_digest(snapshot):
    return hashlib.sha256(json.dumps(idempotency_snapshot_document(snapshot),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def idempotency_snapshot_response(snapshot,*,replayed):
    from starlette.responses import Response
    row=idempotency_snapshot(**snapshot)
    return idempotency_replay_headers(Response(row["body"],status_code=row["status"],headers={**row["headers"],"Cache-Control":"no-store"}),replayed=replayed)

def idempotency_record(envelope,snapshot):
    return {"envelope":envelope_validate_v2(envelope),"snapshot":idempotency_snapshot_document(snapshot)}

def idempotency_record_replay(record,envelope):
    if not envelope_require_replay_v2(record["envelope"],envelope):raise ValueError("No replay")
    return idempotency_snapshot_response(idempotency_snapshot_load(record["snapshot"]),replayed=True)

def idempotency_claim_result(value):
    if value not in ("claimed","busy","conflict"):raise ValueError("Invalid claim outcome")
    return value

def idempotency_execute(envelope,claim,complete,execute):
    from .orm_tools import sync_call
    from fastapi import HTTPException
    envelope=envelope_validate_v2(envelope)
    outcome=sync_call(claim,envelope)
    if isinstance(outcome,dict):return idempotency_record_replay(outcome,envelope)
    if idempotency_claim_result(outcome)!="claimed":raise HTTPException(409,"Idempotency request unavailable")
    snapshot=idempotency_snapshot(**sync_call(execute))
    if sync_call(complete,envelope,idempotency_record(envelope,snapshot)) is not True:raise RuntimeError("Idempotency completion conflict")
    return idempotency_snapshot_response(snapshot,replayed=False)

def idempotency_execution_service(claim,complete):
    if not callable(claim) or not callable(complete):raise TypeError("Expected store adapters")
    return lambda envelope,execute:idempotency_execute(envelope,claim,complete,execute)
