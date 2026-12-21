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
