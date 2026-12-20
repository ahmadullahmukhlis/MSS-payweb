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
