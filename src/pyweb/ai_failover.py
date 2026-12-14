"""Bounded completion fallback without implicit cross-provider data sharing."""
import httpx
from .ai import Provider
def complete_with_fallback(providers,messages,*,authorize):
    if not callable(authorize):raise TypeError("Provider admission policy required")
    if not isinstance(providers,(list,tuple)) or not 1<=len(providers)<=3:
        raise ValueError("Invalid provider selection")
    if not isinstance(messages,list) or not 1<=len(messages)<=64 or any(not isinstance(m,dict) or set(m)!={"role","content"} or m["role"] not in ("system","user","assistant") or not isinstance(m["content"],str) for m in messages):
        raise ValueError("Invalid completion messages")
    if sum(len(m["content"].encode()) for m in messages)>65536:raise ValueError("Input exceeds budget")
    seen=set()
    for entry in providers:
        if not isinstance(entry,(list,tuple)) or len(entry)!=2:raise ValueError("Invalid provider")
        name,provider=entry
        if not isinstance(name,str) or not 1<=len(name)<=80 or name in seen or not callable(getattr(provider,"complete",None)):raise ValueError("Invalid provider")
        seen.add(name)
    attempts=0
    for name,provider in providers:
        # The application must explicitly approve sending this request to each provider.
        if authorize(name) is not True:continue
        attempts+=1
        try:result=provider.complete([dict(m) for m in messages])
        except httpx.ConnectError:continue
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code not in (429,502,503,504):raise
            continue
        if not isinstance(result,str) or len(result.encode())>262144:raise ValueError("Invalid completion response")
        return {"provider":name,"answer":result}
    if not attempts:raise PermissionError("No authorized provider")
    raise RuntimeError("Authorized providers unavailable")
