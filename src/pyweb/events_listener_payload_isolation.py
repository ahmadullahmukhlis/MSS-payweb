from copy import deepcopy

def listen_isolated(events,name,listener):
    if not callable(listener):raise TypeError("Listener required")
    def receive(payload):
        return listener(deepcopy(payload))
    events.listen(name,receive)
    return receive

def validate_payload_budget(max_bytes):
    if type(max_bytes) is not int or not 1<=max_bytes<=1048576:raise ValueError("Invalid payload budget")
    return max_bytes

def json_snapshot(payload,*,max_bytes=65536):
    import json
    validate_payload_budget(max_bytes)
    raw=json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    if len(raw.encode("utf-8"))>max_bytes:raise ValueError("Payload exceeds budget")
    return json.loads(raw)

def payload_bytes(payload):
    import json
    return len(json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8"))

def isolated_callback(listener,*,copier=deepcopy):
    if not callable(listener) or not callable(copier):raise TypeError("Callbacks required")
    def receive(payload):return listener(copier(payload))
    return receive

def json_isolated_callback(listener,*,max_bytes=65536):
    validate_payload_budget(max_bytes)
    return isolated_callback(listener,copier=lambda p:json_snapshot(p,max_bytes=max_bytes))

def listen_json_isolated(events,name,listener,*,max_bytes=65536):
    receive=json_isolated_callback(listener,max_bytes=max_bytes)
    events.listen(name,receive)
    return receive

def async_isolated_callback(listener,*,copier=deepcopy):
    import inspect
    if not callable(listener) or not callable(copier):raise TypeError("Callbacks required")
    async def receive(payload):
        value=listener(copier(payload))
        return await value if inspect.isawaitable(value) else value
    return receive

def listen_async_isolated(events,name,listener,*,max_bytes=65536):
    validate_payload_budget(max_bytes)
    receive=async_isolated_callback(listener,copier=lambda p:json_snapshot(p,max_bytes=max_bytes))
    events.listen(name,receive)
    return receive

def project_payload(payload,fields):
    if not isinstance(payload,dict) or not isinstance(fields,(list,tuple)) or len(fields)>100 or any(not isinstance(k,str) for k in fields) or len(set(fields))!=len(fields) or not set(fields)<=payload.keys():raise ValueError("Invalid payload projection")
    return {k:payload[k] for k in fields}

def listen_projected(events,name,listener,fields,*,max_bytes=65536):
    if not isinstance(fields,(list,tuple)):raise ValueError("Expected fields")
    fields=tuple(fields);validate_payload_budget(max_bytes)
    receive=isolated_callback(listener,copier=lambda p:json_snapshot(project_payload(p,fields),max_bytes=max_bytes))
    events.listen(name,receive)
    return receive

