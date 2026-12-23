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

def failover_providers(providers):
    if not isinstance(providers,(tuple,list)) or not 1<=len(providers)<=3:raise ValueError('Invalid provider selection')
    result={}
    for row in providers:
        if not isinstance(row,(tuple,list)) or len(row)!=2:raise ValueError('Invalid provider')
        name,provider=row
        if not isinstance(name,str) or not 1<=len(name)<=80 or name in result or not callable(getattr(provider,'complete',None)):raise ValueError('Invalid provider')
        result[name]=provider
    return result

def failover_messages(messages,*,maximum_bytes=65536):
    if type(maximum_bytes) is not int or not 1<=maximum_bytes<=65536 or not isinstance(messages,list) or not 1<=len(messages)<=64 or any(not isinstance(v,dict) or set(v)!={'role','content'} or v['role'] not in ('system','user','assistant') or not isinstance(v['content'],str) for v in messages):raise ValueError('Invalid messages')
    if sum(len(v['content'].encode()) for v in messages)>maximum_bytes:raise ValueError('Input exceeds budget')
    return [dict(v) for v in messages]

def failover_selection(providers,names):
    rows=failover_providers(providers)
    if not isinstance(names,(tuple,list)) or not names or len(set(names))!=len(names) or not set(names)<=rows.keys():raise ValueError('Invalid route')
    return tuple((n,rows[n]) for n in names)

def failover_authorized_names(providers,authorize):
    from .orm_tools import sync_call
    if not callable(authorize):raise TypeError('Authorization required')
    return tuple(n for n in failover_providers(providers) if sync_call(authorize,n) is True)

def failover_retryable(error):
    return isinstance(error,httpx.ConnectError) or isinstance(error,httpx.HTTPStatusError) and error.response.status_code in (429,502,503,504)

def failover_policy(*,max_attempts=3,max_input_bytes=65536,max_output_bytes=262144):
    if any(type(v) is not int for v in (max_attempts,max_input_bytes,max_output_bytes)) or not 1<=max_attempts<=3 or not 1<=max_input_bytes<=65536 or not 1<=max_output_bytes<=262144:raise ValueError('Invalid failover budget')
    return {'max_attempts':max_attempts,'max_input_bytes':max_input_bytes,'max_output_bytes':max_output_bytes}

def failover_attempt_plan(providers,messages,authorize,**policy):
    p=failover_policy(**policy);failover_messages(messages,maximum_bytes=p['max_input_bytes'])
    names=failover_authorized_names(providers,authorize)
    if not names:raise PermissionError('No authorized provider')
    return names[:p['max_attempts']]

def complete_with_report(providers,messages,*,authorize,**policy):
    from .orm_tools import sync_call
    p=failover_policy(**policy);rows=failover_providers(providers);message=failover_messages(messages,maximum_bytes=p['max_input_bytes']);attempts=[]
    if not callable(authorize):raise TypeError('Authorization required')
    for name,provider in rows.items():
        if len(attempts)>=p['max_attempts']:break
        if sync_call(authorize,name) is not True:continue
        try:answer=sync_call(provider.complete,[dict(v) for v in message])
        except (httpx.ConnectError,httpx.HTTPStatusError) as exc:
            if not failover_retryable(exc):raise
            attempts.append({'provider':name,'status':'unavailable'});continue
        if not isinstance(answer,str) or len(answer.encode())>p['max_output_bytes']:raise ValueError('Invalid completion response')
        attempts.append({'provider':name,'status':'completed'})
        return {'provider':name,'answer':answer,'attempts':tuple(attempts)}
    if not attempts:raise PermissionError('No authorized provider')
    raise RuntimeError('Authorized providers unavailable')

def complete_selected(providers,messages,names,*,authorize,**policy):
    return complete_with_report(failover_selection(providers,names),messages,authorize=authorize,**policy)

def failover_public_report(result):
    if not isinstance(result,dict) or not isinstance(result.get('attempts'),tuple) or not isinstance(result.get('provider'),str):raise ValueError('Invalid report')
    return {'provider':result['provider'],'attempts':tuple({'provider':v['provider'],'status':v['status']} for v in result['attempts'])}
