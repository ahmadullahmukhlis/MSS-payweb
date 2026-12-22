import re
_FIELD=re.compile(r"[!#$%&'+.^_`|~0-9A-Za-z-]+")
def vary(response,*fields):
    if len(fields)>128 or any(not isinstance(f,str) or not 1<=len(f)<=128 or not _FIELD.fullmatch(f) for f in fields):raise ValueError("Invalid header field")
    lines=response.headers.getlist("vary")
    if sum(len(v) for v in lines)>8192:raise ValueError("Vary header too large")
    existing=[v.strip() for line in lines for v in line.split(",") if v.strip()]
    if "*" in existing:
        response.headers["Vary"]="*"
        return response
    if any(not _FIELD.fullmatch(f) for f in existing):raise ValueError("Invalid existing Vary field")
    seen=set();result=[]
    for field in (*existing,*fields):
        if field.lower() not in seen:
            result.append(field);seen.add(field.lower())
    if sum(map(len,result))+max(0,len(result)-1)*2>8192:raise ValueError('Vary header too large')
    if len(result)>128:raise ValueError("Too many Vary fields")
    if result:response.headers["Vary"]=", ".join(result)
    return response

def validate_field(field):
    import re
    if not isinstance(field,str) or not 1<=len(field)<=128 or not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+",field) or field=="*":raise ValueError("Invalid field")
    return field.lower()

def parse_vary(value):
    if not isinstance(value,str) or len(value)>8192:raise ValueError("Invalid Vary")
    if not value.strip():return ()
    fields=[v.strip() for v in value.split(",")]
    if "*" in fields:return ("*",)
    return tuple(dict.fromkeys(validate_field(v) for v in fields))

def vary_fields(response):
    return parse_vary(",".join(response.headers.getlist("vary")))

def set_vary(response,*fields):
    if len(fields)>100:raise ValueError("Too many fields")
    if any(not isinstance(field,str) or (field!="*" and not validate_field(field)) for field in fields):raise ValueError("Invalid field")
    value=parse_vary(",".join(fields))
    if value:response.headers["Vary"]=", ".join(value)
    elif "Vary" in response.headers:del response.headers["Vary"]
    return response

def merge_vary(response,*fields):
    return set_vary(response,*vary_fields(response),*fields)

def remove_vary(response,*fields):
    current=vary_fields(response)
    if current==("*",):return response
    excluded={validate_field(f) for f in fields}
    return set_vary(response,*(f for f in current if f not in excluded))

def varies_on(response,field):
    field=validate_field(field);current=vary_fields(response)
    return current==("*",) or field in current

def vary_all(response):
    return set_vary(response,"*")

def vary_dimensions(response,request_headers):
    fields=vary_fields(response)
    if fields==("*",):raise ValueError("Wildcard cannot form a reusable cache variant")
    return tuple((field,tuple(request_headers.getlist(field))) for field in sorted(fields))

def variant_matches(response,left,right):
    if vary_fields(response)==("*",):return False
    return vary_dimensions(response,left)==vary_dimensions(response,right)


def variant_key(response,request_headers,*,namespace='default'):
    import hashlib,json
    if not isinstance(namespace,str) or not 1<=len(namespace)<=256:raise ValueError('Invalid namespace')
    rows=vary_dimensions(response,request_headers)
    if sum(len(v) for _,values in rows for v in values)>16384:raise ValueError('Variant budget exceeded')
    return hashlib.sha256(json.dumps([namespace,rows],separators=(',',':')).encode()).hexdigest()


def vary_inventory(values):
    from itertools import islice
    if isinstance(values,(str,bytes)):raise ValueError('Expected headers')
    rows=tuple(islice(values,129))
    if len(rows)>128 or any(not isinstance(v,str) for v in rows):raise ValueError('Invalid inventory')
    return parse_vary(','.join(rows))


def vary_union(*values):
    if not 1<=len(values)<=32:raise ValueError('Invalid values')
    return vary_inventory(values)


def vary_is_reusable(response):
    return vary_fields(response)!=('*',)


def vary_require(response,*fields):
    if any(not varies_on(response,k) for k in fields):raise ValueError('Required Vary dimension missing')
    return response


def vary_report(response,request_headers):
    fields=vary_fields(response)
    return {'fields':fields,'reusable':fields!=('*',),'dimensions':vary_dimensions(response,request_headers) if fields!=('*',) else None}


def vary_variant_index(response,requests,*,namespace='default'):
    from itertools import islice
    rows=tuple(islice(requests,1001))
    if len(rows)>1000:raise ValueError('Request inventory too large')
    result={}
    for i,headers in enumerate(rows):result.setdefault(variant_key(response,headers,namespace=namespace),[]).append(i)
    return {k:tuple(v) for k,v in result.items()}


def vary_select(response,requests,target):
    from itertools import islice
    rows=tuple(islice(requests,1001))
    if len(rows)>1000:raise ValueError('Request inventory too large')
    return tuple(i for i,v in enumerate(rows) if variant_matches(response,v,target))


def vary_private(response):
    response.headers['Cache-Control']='private, no-store'
    return merge_vary(response,'Authorization','Cookie')


def vary_negotiated(response,*,language=False,encoding=False):
    if type(language) is not bool or type(encoding) is not bool:raise ValueError('Invalid negotiation policy')
    return merge_vary(response,'Accept',*(['Accept-Language'] if language else []),*(['Accept-Encoding'] if encoding else []))

def vary_scope_fields(scope,fields):
    from itertools import islice
    if not isinstance(fields,(list,tuple)) or len(fields)>100: raise ValueError("Invalid fields")
    wanted=tuple(dict.fromkeys(validate_field(f) for f in fields))
    rows=tuple(islice(scope.get("headers",()),1001))
    if len(rows)>1000: raise ValueError("Header budget exceeded")
    result={k:[] for k in wanted}
    for name,value in rows:
        if not isinstance(name,bytes) or not isinstance(value,bytes): raise ValueError("Invalid ASGI headers")
        key=name.decode("ascii").lower()
        if key in result: result[key].append(value.decode("latin-1"))
    return {k:tuple(v) for k,v in result.items()}

def vary_asgi_message(message,fields):
    from starlette.responses import Response
    if message.get("type")!="http.response.start": return message
    if not isinstance(fields,(list,tuple)) or len(fields)>100: raise ValueError("Invalid fields")
    response=Response()
    response.raw_headers=list(message.get("headers",[]))
    merge_vary(response,*fields)
    return {**message,"headers":response.raw_headers}

def vary_scope_sensitive(scope):
    rows=vary_scope_fields(scope,["Authorization","Cookie"])
    return bool(rows["authorization"] or rows["cookie"])

def vary_private_message(message):
    if message.get("type")!="http.response.start": return message
    from .http_no_store_dependency import rewrite_headers
    return vary_asgi_message({**message,"headers":rewrite_headers(message.get("headers",[]))},["Authorization","Cookie"])

def vary_middleware(app,fields,*,predicate=None):
    if not callable(app) or (predicate is not None and not callable(predicate)): raise TypeError("Invalid middleware")
    if not isinstance(fields,(list,tuple)) or len(fields)>100: raise ValueError("Invalid fields")
    fields=tuple(validate_field(f) for f in fields)
    async def wrapped(scope,receive,send):
        if scope.get("type")!="http" or (predicate is not None and predicate(scope) is not True): return await app(scope,receive,send)
        async def observed(message): await send(vary_asgi_message(message,fields))
        return await app(scope,receive,observed)
    return wrapped

def vary_sensitive_middleware(app):
    if not callable(app): raise TypeError("Expected ASGI app")
    async def wrapped(scope,receive,send):
        if scope.get("type")!="http" or not vary_scope_sensitive(scope): return await app(scope,receive,send)
        async def observed(message): await send(vary_private_message(message))
        return await app(scope,receive,observed)
    return wrapped

def vary_policy_report(response,required):
    if not isinstance(required,(list,tuple)) or len(required)>100: raise ValueError("Invalid required fields")
    fields=vary_fields(response)
    missing=tuple(k for k in dict.fromkeys(validate_field(f) for f in required) if fields!=("*",) and k not in fields)
    return {"fields":fields,"missing":missing,"reusable":fields!=("*",)}

def vary_response_has_set_cookie(response):
    return bool(response.headers.getlist("set-cookie"))

def vary_response_reusable(response,*,shared=False):
    if type(shared) is not bool: raise ValueError("Invalid cache type")
    directives={v.strip().lower().split("=",1)[0] for line in response.headers.getlist("Cache-Control") for v in line.split(",")}
    return vary_is_reusable(response) and "no-store" not in directives and (not shared or ("private" not in directives and not vary_response_has_set_cookie(response) and not varies_on(response,"Authorization") and not varies_on(response,"Cookie")))

def vary_policy_apply(response,fields,*,shared=False):
    if not isinstance(fields,(list,tuple)) or len(fields)>100: raise ValueError("Invalid fields")
    if type(shared) is not bool: raise ValueError("Invalid cache type")
    merge_vary(response,*fields)
    if shared and not vary_response_reusable(response,shared=True):
        from .http_no_store_dependency import apply_no_store
        return apply_no_store(response)
    return response

def vary_require_reusable(response,*,shared=False):
    if not vary_response_reusable(response,shared=shared): raise ValueError('Response is not reusable')
    return response

def vary_safe_variant_key(response,request_headers,*,namespace='default',shared=False):
    vary_require_reusable(response,shared=shared)
    return variant_key(response,request_headers,namespace=namespace)

def vary_policy_difference(previous,current):
    a,b=map(lambda r:set(vary_fields(r)),(previous,current))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b))}

def vary_require_exact(response,fields):
    if not isinstance(fields,(list,tuple)) or len(fields)>100: raise ValueError('Invalid fields')
    expected=tuple(sorted(set(validate_field(f) for f in fields)))
    if tuple(sorted(vary_fields(response)))!=expected: raise ValueError('Unexpected Vary policy')
    return response

def vary_variant_groups(response,requests,*,namespace='default',shared=False):
    vary_require_reusable(response,shared=shared)
    return tuple(vary_variant_index(response,requests,namespace=namespace).values())

def vary_variant_count(response,requests,**options):
    return len(vary_variant_groups(response,requests,**options))

def vary_variant_budget(response,requests,*,maximum,namespace='default',shared=False):
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid variant budget')
    rows=vary_variant_groups(response,requests,namespace=namespace,shared=shared)
    if len(rows)>maximum: raise ValueError('Variant budget exceeded')
    return rows

def vary_require_shared_safe(response,fields=()):
    if not isinstance(fields,(list,tuple)) or len(fields)>100: raise ValueError('Invalid fields')
    vary_require(response,*fields)
    return vary_require_reusable(response,shared=True)

def vary_sensitive_dimensions(response):
    fields=vary_fields(response)
    return ('*',) if fields==('*',) else tuple(k for k in fields if k in ('authorization','cookie'))

def vary_reuse_report(response,*,shared=False):
    return {'fields':vary_fields(response),'reusable':vary_response_reusable(response,shared=shared),'sensitive_dimensions':vary_sensitive_dimensions(response),'sets_cookie':vary_response_has_set_cookie(response)}

def vary_cache_contract(fields,*,shared=False):
    if not isinstance(fields,(tuple,list)) or len(fields)>100 or type(shared) is not bool:raise ValueError('Invalid contract')
    rows=tuple(sorted(set(validate_field(v) for v in fields)))
    if shared and set(rows)&{'cookie','authorization'}:raise ValueError('Sensitive shared cache dimensions')
    return {'fields':rows,'shared':shared}

def vary_cache_contract_report(response,policy):
    row=vary_cache_contract(**policy);actual=vary_fields(response);expected=set(row['fields']);reusable=vary_response_reusable(response,shared=row['shared'])
    return {'ready':set(actual)==expected and reusable,'missing':tuple(sorted(expected-set(actual))),'extra':tuple(sorted(set(actual)-expected)),'reusable':reusable}

def vary_cache_contract_require(response,policy):
    if not vary_cache_contract_report(response,policy)['ready']:raise ValueError('Cache contract mismatch')
    return response

def vary_cache_contract_key(response,headers,policy,*,namespace='default'):
    vary_cache_contract_require(response,policy)
    return vary_safe_variant_key(response,headers,namespace=namespace,shared=policy['shared'])

def vary_cache_contract_digest(policy):
    import hashlib,json
    return hashlib.sha256(json.dumps(vary_cache_contract(**policy),sort_keys=True).encode()).hexdigest()

def vary_cache_contract_verify(policy,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(vary_cache_contract_digest(policy),digest):raise ValueError('Contract mismatch')
    return vary_cache_contract(**policy)

def vary_cache_contract_apply(response,policy):
    row=vary_cache_contract(**policy)
    set_vary(response,*row['fields'])
    return vary_cache_contract_require(response,row)

def vary_cache_contract_fleet(responses,policies):
    if not isinstance(responses,dict) or not isinstance(policies,dict) or responses.keys()!=policies.keys() or len(responses)>100:raise ValueError('Invalid fleet')
    return {k:vary_cache_contract_report(v,policies[k]) for k,v in responses.items()}

def vary_cache_contract_gate(responses,policies):
    r=vary_cache_contract_fleet(responses,policies)
    if any(not v['ready'] for v in r.values()):raise RuntimeError('Cache contract failed')
    return r

def vary_cache_contract_changes(before,after):
    a,b=map(lambda v:vary_cache_contract(**v),(before,after))
    return {'added':tuple(sorted(set(b['fields'])-set(a['fields']))),'removed':tuple(sorted(set(a['fields'])-set(b['fields']))),'shared_changed':a['shared']!=b['shared']}
