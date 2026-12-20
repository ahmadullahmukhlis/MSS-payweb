import hashlib,json
def checkout_key(principal,request_id,plan,customer,mode="subscription"):
    values=[principal,request_id,plan,customer,mode]
    if any(not isinstance(v,str) or not v or len(v)>255 for v in values):raise ValueError("Invalid checkout identity")
    if mode not in ("subscription","payment"):raise ValueError("Invalid mode")
    # Bind the request key to the principal and stable operation, not mutable parameters.
    key=hashlib.sha256(json.dumps(values[:2],separators=(",",":")).encode()).hexdigest()
    fingerprint=hashlib.sha256(json.dumps(values[2:],separators=(",",":")).encode()).hexdigest()
    return key,fingerprint
def create_checked(checkout,store,*,principal,request_id,plan,customer,mode="subscription"):
    key,fingerprint=checkout_key(principal,request_id,plan,customer,mode)
    if store.reserve(key,fingerprint) is not True:raise ValueError("Conflicting checkout request")
    return checkout.create(plan,customer,key,mode=mode)

def prepare_checkout(principal,request_id,plan,customer,mode="subscription"):
    key,fingerprint=checkout_key(principal,request_id,plan,customer,mode)
    return {"key":key,"fingerprint":fingerprint,"plan":plan,"customer":customer,"mode":mode}

def validate_checkout_request(request):
    if not isinstance(request,dict) or set(request)!={"principal","request_id","plan","customer","mode"}:
        raise ValueError("Invalid checkout request")
    return prepare_checkout(**request)

def same_request(left,right):
    a,b=map(validate_checkout_request,(left,right))
    return a["key"]==b["key"] and a["fingerprint"]==b["fingerprint"]

def request_conflict(left,right):
    a,b=map(validate_checkout_request,(left,right))
    return a["key"]==b["key"] and a["fingerprint"]!=b["fingerprint"]

def prepare_checkout_batch(requests):
    if not isinstance(requests,(list,tuple)) or not 1<=len(requests)<=100:
        raise ValueError("Invalid checkout batch")
    rows=[];seen={}
    for request in requests:
        row=validate_checkout_request(request)
        if row["key"] in seen:
            if seen[row["key"]]!=row["fingerprint"]:
                raise ValueError("Conflicting checkout batch")
            continue
        seen[row["key"]]=row["fingerprint"];rows.append(row)
    return tuple(rows)

def reserve_checkout(store,request):
    row=validate_checkout_request(request)
    if store.reserve(row["key"],row["fingerprint"]) is not True:
        raise ValueError("Conflicting checkout request")
    return row

def create_authorized(checkout,store,request,*,actor,authorize):
    validate_checkout_request(request)
    if actor is None or not callable(authorize) or authorize(actor,request["principal"],request["customer"],request["plan"],request["mode"]) is not True:
        raise PermissionError("Checkout denied")
    return create_checked(checkout,store,**request)

def batch_conflicts(requests):
    if not isinstance(requests,(list,tuple)) or len(requests)>100:
        raise ValueError("Invalid checkout batch")
    seen={};conflicts=set()
    for request in requests:
        row=validate_checkout_request(request)
        if seen.setdefault(row["key"],row["fingerprint"])!=row["fingerprint"]:
            conflicts.add(row["key"])
    return tuple(sorted(conflicts))

def checkout_batch_report(requests):
    rows=prepare_checkout_batch(requests)
    from collections import Counter
    return {"requests":len(requests),"unique":len(rows),"modes":dict(Counter(row["mode"] for row in rows))}

def require_distinct_requests(requests):
    rows=prepare_checkout_batch(requests)
    if len(rows)!=len(requests):
        raise ValueError("Repeated checkout request")
    return rows
