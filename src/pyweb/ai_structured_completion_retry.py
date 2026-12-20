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
