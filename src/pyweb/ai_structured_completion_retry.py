"""Retry invalid generated JSON, but never retry transport exceptions."""
from pydantic import BaseModel
from .ai_structured_completion_schema import complete_structured

class InvalidCompletion(RuntimeError): pass

class _Capture:
    def __init__(self,provider,max_bytes):
        self.provider=provider;self.max_bytes=max_bytes
    def complete(self,messages):
        raw=self.provider.complete(messages)
        # Distinguish transport ValueError from validator ValueError.
        if not isinstance(raw,str) or len(raw.encode("utf-8"))>self.max_bytes:
            raise InvalidCompletion("Invalid completion payload")
        return raw

def complete_with_retry(provider,messages,schema,*,attempts=2,max_bytes=65536):
    if type(attempts) is not int or not 1<=attempts<=5 or type(max_bytes) is not int or not 1<=max_bytes<=1048576:
        raise ValueError("Invalid retry policy")
    if not isinstance(schema,type) or not issubclass(schema,BaseModel) or schema.model_config.get("extra")!="forbid":
        raise TypeError("Strict named schema required")
    if not isinstance(messages,list) or not 1<=len(messages)<=64 or any(not isinstance(m,dict) or set(m)!={"role","content"} or m["role"] not in ("system","user","assistant") or not isinstance(m["content"],str) for m in messages) or sum(len(m["content"].encode("utf-8")) for m in messages)>65536:
        raise ValueError("Invalid messages")
    original=[dict(m) for m in messages]
    class Guarded:
        def complete(self,request):
            try: return _Capture(provider,max_bytes).complete(request)
            except ValueError as exc: raise InvalidCompletion("Provider error") from exc
    for i in range(attempts):
        request=original if i==0 else original+[{"role":"user","content":"Return valid JSON matching the requested schema only."}]
        try: return complete_structured(Guarded(),request,schema,max_bytes=max_bytes)
        except ValueError:
            if i+1==attempts: raise

def structured_retry_policy(*,attempts=2,max_bytes=65536,max_input_bytes=131072,max_total_bytes=262144):
    if type(attempts) is not int or not 1<=attempts<=5 or any(type(v) is not int or not 1<=v<=1048576 for v in (max_bytes,max_input_bytes,max_total_bytes)):
        raise ValueError("Invalid retry policy")
    return {"attempts":attempts,"max_bytes":max_bytes,"max_input_bytes":max_input_bytes,"max_total_bytes":max_total_bytes}

def structured_retry_messages(messages,schema,policy):
    from .ai_structured_completion_schema import prepare_messages
    policy=structured_retry_policy(**policy)
    return prepare_messages(schema,messages,max_input_bytes=policy["max_input_bytes"])

def structured_attempt_bytes(raw):
    if not isinstance(raw,str):raise ValueError("Expected text completion")
    return len(raw.encode("utf-8"))

def structured_attempt_report(number,size,accepted):
    if type(number) is not int or number<1 or type(size) is not int or size<0 or type(accepted) is not bool:raise ValueError("Invalid attempt")
    return {"attempt":number,"bytes":size,"accepted":accepted}

def structured_retry_checked(provider,messages,schema,*,policy=None,observe=None):
    from .ai_structured_completion_schema import decode_structured
    from .orm_tools import sync_call
    import json
    policy=structured_retry_policy(**(policy or {}))
    rows=structured_retry_messages(messages,schema,policy)
    if observe is not None and not callable(observe):raise TypeError("Expected observer")
    total=0;reports=[]
    for attempt in range(1,policy["attempts"]+1):
        request=[dict(v) for v in rows]
        if attempt>1:request.append({"role":"user","content":"Return only valid JSON matching the schema."})
        if len(json.dumps(request,ensure_ascii=False).encode())>policy["max_input_bytes"]:raise InvalidCompletion("Retry input exceeds budget")
        raw=sync_call(provider.complete,request)
        size=structured_attempt_bytes(raw);total+=size
        if total>policy["max_total_bytes"]:raise InvalidCompletion("Completion budget exceeded")
        try:value=decode_structured(raw,schema,max_bytes=policy["max_bytes"])
        except (ValueError,RecursionError):accepted=False
        else:accepted=True
        report=structured_attempt_report(attempt,size,accepted);reports.append(report)
        if observe is not None:sync_call(observe,dict(report))
        if accepted:return {"value":value,"attempts":tuple(reports),"bytes":total}
    raise InvalidCompletion("Structured completion attempts exhausted")

def structured_retry_result(provider,messages,schema,**options):
    return structured_retry_checked(provider,messages,schema,**options)["value"]

def structured_retry_summary(report):
    rows=tuple(report["attempts"])
    for row in rows:structured_attempt_report(row["attempt"],row["bytes"],row["accepted"])
    return {"attempts":len(rows),"bytes":sum(v["bytes"] for v in rows),"retries":max(0,len(rows)-1)}

def structured_retry_batch(provider,requests,schema,*,policy=None,max_requests=10):
    from itertools import islice
    if type(max_requests) is not int or not 1<=max_requests<=100:raise ValueError("Invalid batch budget")
    requests=tuple(islice(requests,max_requests+1))
    if len(requests)>max_requests:raise ValueError("Request budget exceeded")
    policy=structured_retry_policy(**(policy or {}))
    for messages in requests:structured_retry_messages(messages,schema,policy)
    return tuple(structured_retry_checked(provider,messages,schema,policy=policy) for messages in requests)

def structured_retry_budget_remaining(report,policy):
    policy=structured_retry_policy(**policy)
    summary=structured_retry_summary(report)
    return {"attempts":max(0,policy["attempts"]-summary["attempts"]),"bytes":max(0,policy["max_total_bytes"]-summary["bytes"])}

def structured_retry_provider(provider,schema,*,policy=None):
    policy=structured_retry_policy(**(policy or {}))
    return lambda messages:structured_retry_result(provider,messages,schema,policy=policy)
