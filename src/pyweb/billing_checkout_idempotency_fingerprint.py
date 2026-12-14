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
