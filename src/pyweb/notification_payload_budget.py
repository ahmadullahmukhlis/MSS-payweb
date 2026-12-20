import json

def encode_notification(payload, *, maximum=65536):
    if not isinstance(payload,dict) or type(maximum) is not int or maximum<2:
        raise ValueError("Invalid notification configuration")
    if any(not isinstance(k,str) for k in payload): raise ValueError("Expected string keys")
    data=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    if len(data)>maximum: raise ValueError("Notification exceeds budget")
    return data
