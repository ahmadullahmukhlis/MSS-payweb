import json

def encode_notification(payload, *, maximum=65536):
    if not isinstance(payload,dict) or type(maximum) is not int or maximum<2:
        raise ValueError("Invalid notification configuration")
    pending=[(payload,0)]
    seen=0
    while pending:
        item,depth=pending.pop()
        seen+=1
        if depth>64 or seen>100000:raise ValueError("Notification structure exceeds budget")
        if isinstance(item,dict):
            if any(not isinstance(k,str) for k in item):raise ValueError("Expected string keys")
            if len(item)+len(pending)+seen>100000:raise ValueError("Notification structure exceeds budget")
            pending.extend((v,depth+1) for v in item.values())
        elif isinstance(item,(list,tuple)):
            if len(item)+len(pending)+seen>100000:raise ValueError("Notification structure exceeds budget")
            pending.extend((v,depth+1) for v in item)
    data=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    if len(data)>maximum: raise ValueError("Notification exceeds budget")
    return data


def decode_notification(raw,*,maximum=65536):
    import math
    if not isinstance(raw,bytes) or type(maximum) is not int or not 2<=maximum<=16777216 or len(raw)>maximum: raise ValueError('Invalid payload budget')
    def pairs(items):
        row={}
        for k,v in items:
            if k in row: raise ValueError('Duplicate key')
            row[k]=v
        return row
    def reject(v): raise ValueError('Invalid number')
    def finite(v):
        n=float(v)
        if not math.isfinite(n): raise ValueError('Invalid number')
        return n
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=reject,parse_float=finite)
    encode_notification(value,maximum=maximum)
    return value


def notification_bytes(payload,**limits):
    return len(encode_notification(payload,**limits))


def notification_digest(payload,*,maximum=65536):
    import hashlib
    value=decode_notification(encode_notification(payload,maximum=maximum),maximum=maximum)
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


def notification_document(payload,*,version=1,maximum=65536):
    if type(version) is not int or not 1<=version<=2**31-1: raise ValueError('Invalid version')
    return encode_notification({'version':version,'payload':payload},maximum=maximum)


def notification_open_document(raw,*,version=1,maximum=65536):
    value=decode_notification(raw,maximum=maximum)
    if set(value)!={'version','payload'} or type(version) is not int or type(value['version']) is not int or version!=value['version'] or not isinstance(value['payload'],dict): raise ValueError('Invalid document')
    return value['payload']


def notification_project(payload,fields,*,maximum=65536):
    if not isinstance(fields,(tuple,list)) or len(fields)>1000 or any(not isinstance(k,str) for k in fields): raise ValueError('Invalid fields')
    value=decode_notification(encode_notification(payload,maximum=maximum),maximum=maximum)
    return {k:value[k] for k in fields}


def notification_merge(payload,updates,*,maximum=65536):
    a,b=(decode_notification(encode_notification(v,maximum=maximum),maximum=maximum) for v in (payload,updates))
    return decode_notification(encode_notification({**a,**b},maximum=maximum),maximum=maximum)


def notification_batch_encode(payloads,*,maximum=65536,max_total=1048576):
    from itertools import islice
    if type(max_total) is not int or not 2<=max_total<=16777216: raise ValueError('Invalid total budget')
    rows=[];total=0
    for value in islice(payloads,1001):
        if len(rows)>=1000: raise ValueError('Batch too large')
        raw=encode_notification(value,maximum=min(maximum,max_total-total));rows.append(raw);total+=len(raw)
    return tuple(rows)


def notification_batch_decode(payloads,*,maximum=65536,max_total=1048576):
    from itertools import islice
    if type(max_total) is not int or not 2<=max_total<=16777216: raise ValueError('Invalid total budget')
    rows=[];total=0
    for raw in islice(payloads,1001):
        if len(rows)>=1000 or not isinstance(raw,bytes): raise ValueError('Invalid batch')
        total+=len(raw)
        if total>max_total: raise ValueError('Batch too large')
        rows.append(decode_notification(raw,maximum=maximum))
    return tuple(rows)


def notification_budget_report(payload,*,maximum=65536):
    size=notification_bytes(payload,maximum=maximum)
    return {'bytes':size,'remaining':maximum-size}
