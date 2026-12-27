from threading import RLock
class PriorityEvents:
    def __init__(self,*,maximum=10000):
        if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError("Invalid listener budget")
        self._lock=RLock()
        self._listeners={}
        self._next=0
        self.maximum=maximum
    def listen(self,event,listener,*,priority=0,once=False):
        if not isinstance(event,str) or not 1<=len(event)<=200 or not callable(listener) or type(priority) is not int or not -2**31<=priority<2**31 or type(once) is not bool:
            raise ValueError("Invalid listener")
        with self._lock:
            if len(self._listeners)>=self.maximum:raise ValueError("Listener budget exceeded")
            self._next+=1
            token=self._next
            self._listeners[token]=(event,listener,priority,once)
            return token
    def remove(self,token):
        if type(token) is not int or token<1:return False
        with self._lock:return self._listeners.pop(token,None) is not None
    def inventory(self,event):
        if not isinstance(event,str) or not event:raise ValueError("Invalid event")
        with self._lock:
            rows=sorted(((t,e) for t,e in self._listeners.items() if e[0]==event),key=lambda p:(-p[1][2],p[0]))
            return [{"token":t,"priority":e[2],"once":e[3]} for t,e in rows]
    def _dispatch_snapshot(self,event):
        if not isinstance(event,str) or not 1<=len(event)<=200:
            raise ValueError("Invalid event")
        with self._lock:
            return tuple(sorted(((t,v) for t,v in self._listeners.items() if v[0]==event),key=lambda row:(-row[1][2],row[0])))

    def _claim_listener(self,token,entry):
        with self._lock:
            if self._listeners.get(token) is not entry:
                return False
            if entry[3]:
                del self._listeners[token]
            return True

    def dispatch(self,event,payload=None):
        from .orm_tools import sync_call
        results=[]
        for token,entry in self._dispatch_snapshot(event):
            if self._claim_listener(token,entry):
                results.append(sync_call(entry[1],payload))
        return results

    def has_token(self,token):
        with self._lock: return type(token) is int and token in self._listeners

    def count(self,event=None):
        with self._lock: return sum(event is None or entry[0]==event for entry in self._listeners.values())

    def names(self):
        with self._lock: return tuple(sorted({entry[0] for entry in self._listeners.values()}))

    def reprioritize(self,token,priority):
        if type(token) is not int or type(priority) is not int or not -2**31<=priority<2**31: raise ValueError('Invalid priority')
        with self._lock:
            entry=self._listeners.get(token)
            if entry is None: return False
            self._listeners[token]=(entry[0],entry[1],priority,entry[3]);return True

    def set_once(self,token,once=True):
        if type(token) is not int or type(once) is not bool: raise ValueError('Invalid once flag')
        with self._lock:
            entry=self._listeners.get(token)
            if entry is None: return False
            self._listeners[token]=(*entry[:3],once);return True

    def forget_event(self,event):
        if not isinstance(event,str) or not event: raise ValueError('Invalid event')
        with self._lock:
            tokens=[t for t,v in self._listeners.items() if v[0]==event]
            for t in tokens: del self._listeners[t]
            return len(tokens)

    def clear(self):
        with self._lock:
            count=len(self._listeners);self._listeners.clear();return count

    def remaining_capacity(self):
        with self._lock: return self.maximum-len(self._listeners)

    def dispatch_settled(self,event,payload=None):
        from .orm_tools import sync_call
        results=[];errors={}
        for token,entry in self._dispatch_snapshot(event):
            if not self._claim_listener(token,entry):
                continue
            try:
                results.append((token,sync_call(entry[1],payload)))
            except Exception as exc:
                errors[token]=type(exc).__name__
        return {'results':tuple(results),'errors':errors}

    def dispatch_until(self,event,payload=None):
        from .orm_tools import sync_call
        for token,entry in self._dispatch_snapshot(event):
            if not self._claim_listener(token,entry):
                continue
            result=sync_call(entry[1],payload)
            if result is not None:
                return result
        return None


def validate_registration(event,listener,priority,once):
    if not isinstance(event,str) or not 1<=len(event)<=160 or not callable(listener) or type(priority) is not int or not -10000<=priority<=10000 or type(once) is not bool:raise ValueError("Invalid registration")
    return event,listener,priority,once

def register_checked(events,event,listener,*,priority=0,once=False,max_listeners=1000):
    validate_registration(event,listener,priority,once)
    if type(max_listeners) is not int or not 1<=max_listeners<=10000:raise ValueError("Invalid listener limit")
    with events._lock:
        if len(events._listeners)>=max_listeners:raise ValueError("Listener limit exceeded")
        return events.listen(event,listener,priority=priority,once=once)

def listener_inventory(events,event=None):
    with events._lock:
        rows=[{"token":t,"event":v[0],"priority":v[2],"once":v[3]} for t,v in events._listeners.items() if event is None or v[0]==event]
    return tuple(sorted(rows,key=lambda r:(r["event"],-r["priority"],r["token"])))

def event_names(events):
    return tuple(sorted({r["event"] for r in listener_inventory(events)}))

def listener_counts(events):
    from collections import Counter
    return dict(Counter(r["event"] for r in listener_inventory(events)))

def register_batch(events,entries,*,max_listeners=1000):
    if not isinstance(entries,(list,tuple)) or not 1<=len(entries)<=100 or type(max_listeners) is not int or not 1<=max_listeners<=10000:raise ValueError("Invalid batch")
    rows=tuple(validate_registration(*r) for r in entries)
    with events._lock:
        if len(events._listeners)+len(rows)>min(max_listeners,events.maximum):raise ValueError("Listener limit exceeded")
        return tuple(events.listen(e,f,priority=p,once=o) for e,f,p,o in rows)

def remove_batch(events,tokens):
    if not isinstance(tokens,(tuple,list)) or not 1<=len(tokens)<=100 or any(type(t) is not int or t<1 for t in tokens) or len(set(tokens))!=len(tokens):raise ValueError("Invalid tokens")
    with events._lock:
        return tuple(t for t in tokens if events.remove(t))

def remove_event(events,event,*,confirmed=False):
    if confirmed is not True:raise PermissionError("Removal not confirmed")
    if not isinstance(event,str) or not event:raise ValueError("Invalid event")
    with events._lock:
        tokens=[r["token"] for r in listener_inventory(events,event)]
        for token in tokens:events.remove(token)
        return len(tokens)

def dispatch_checked(events,event,payload=None):
    if not isinstance(event,str) or not 1<=len(event)<=160:raise ValueError("Invalid event")
    return events.dispatch(event,payload)

def registry_report(events):
    rows=listener_inventory(events)
    from collections import Counter
    return {"count":len(rows),"events":dict(Counter(r["event"] for r in rows)),"once":sum(r["once"] for r in rows)}

def listener_token_inventory(events):
    return tuple(r['token'] for r in listener_inventory(events))

def listener_once_inventory(events):
    return tuple(r for r in listener_inventory(events) if r['once'])

def listener_event_exists(events,event):
    return bool(listener_inventory(events,event))

def listener_priority_range(events,event):
    rows=listener_inventory(events,event)
    return (min(r['priority'] for r in rows),max(r['priority'] for r in rows)) if rows else None

def listener_capacity_report(events):
    with events._lock: return {'maximum':events.maximum,'used':len(events._listeners),'remaining':events.remaining_capacity()}

def listener_require_events(events,names):
    if not isinstance(names,(tuple,list)) or len(names)>1000 or any(not isinstance(n,str) or not n for n in names): raise ValueError('Invalid events')
    if not set(names)<=set(event_names(events)): raise ValueError('Required event missing')
    return tuple(names)

def listener_select_tokens(events,tokens):
    if not isinstance(tokens,(list,tuple)) or len(tokens)>1000 or any(type(t) is not int or t<1 for t in tokens): raise ValueError('Invalid tokens')
    return tuple(r for r in listener_inventory(events) if r['token'] in tokens)

def listener_require_capacity(events,count):
    if type(count) is not int or count<0: raise ValueError('Invalid count')
    if count>events.remaining_capacity(): raise RuntimeError('Listener capacity exceeded')
    return count

def listener_remove_once(events,event,*,confirmed=False):
    if confirmed is not True: raise PermissionError('Confirmation required')
    with events._lock:
        tokens=[r['token'] for r in listener_inventory(events,event) if r['once']]
        return tuple(t for t in tokens if events.remove(t))

def listener_registry_contract(events,expected):
    if not isinstance(expected,dict) or len(expected)>1000 or any(not isinstance(k,str) or not k or type(v) is not int or v<0 for k,v in expected.items()): raise ValueError('Invalid contract')
    actual=listener_counts(events)
    return {k:{'expected':v,'actual':actual.get(k,0)} for k,v in expected.items() if actual.get(k,0)!=v}

def listener_scope_entries(entries,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid listener budget")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Listener budget exceeded")
    return tuple(validate_registration(*entry) for entry in rows)

def listener_scope_register(events,entries,*,maximum=100):
    rows=listener_scope_entries(entries,maximum=maximum)
    with events._lock:
        if len(events._listeners)+len(rows)>events.maximum:raise ValueError("Listener budget exceeded")
        return tuple(events.listen(e,f,priority=p,once=o) for e,f,p,o in rows)

def listener_scope_remove(events,tokens):
    return tuple(token for token in tokens if events.remove(token))

def listener_scope(events,entries,*,maximum=100):
    from contextlib import contextmanager
    @contextmanager
    def managed():
        tokens=listener_scope_register(events,entries,maximum=maximum)
        try:yield tokens
        finally:listener_scope_remove(events,tokens)
    return managed()

def listener_when(predicate,listener):
    from .orm_tools import sync_call
    if not callable(predicate) or not callable(listener):raise TypeError("Expected callbacks")
    def invoke(payload):
        decision=sync_call(predicate,payload)
        if type(decision) is not bool:raise TypeError("Predicate must return boolean")
        return sync_call(listener,payload) if decision else None
    return invoke

def listener_transform(transform,listener):
    from .orm_tools import sync_call
    if not callable(transform) or not callable(listener):raise TypeError("Expected callbacks")
    return lambda payload:sync_call(listener,sync_call(transform,payload))

def listener_authorized(authorize,listener,actor):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or not callable(listener):raise ValueError("Invalid policy")
    def invoke(payload):
        if sync_call(authorize,actor,payload) is not True:raise PermissionError("Listener denied")
        return sync_call(listener,payload)
    return invoke

def listener_observed(listener,observer):
    from .orm_tools import sync_call
    if not callable(listener) or not callable(observer):raise TypeError("Expected callbacks")
    def invoke(payload):
        sync_call(observer,"start")
        try:result=sync_call(listener,payload)
        except Exception:
            sync_call(observer,"failed");raise
        sync_call(observer,"completed");return result
    return invoke

def listener_scope_dispatch(events,entries,event,payload=None):
    with listener_scope(events,entries):return events.dispatch_settled(event,payload)

def listener_require_settled(report):
    if report["errors"]:raise RuntimeError("Listener dispatch incomplete")
    return report["results"]

def priority_async_candidates(events,event):
    if not isinstance(event,str) or not 1<=len(event)<=200:raise ValueError("Invalid event")
    with events._lock:return tuple(sorted(((t,v) for t,v in events._listeners.items() if v[0]==event),key=lambda r:(-r[1][2],r[0])))

def priority_async_claim(events,token,entry):
    with events._lock:
        if events._listeners.get(token) is not entry:return False
        if entry[3]:events._listeners.pop(token)
        return True

async def priority_async_invoke(listener,payload):
    import inspect
    result=listener(payload)
    return await result if inspect.isawaitable(result) else result

async def priority_async_dispatch(events,event,payload=None):
    result=[]
    for token,entry in priority_async_candidates(events,event):
        if priority_async_claim(events,token,entry):result.append(await priority_async_invoke(entry[1],payload))
    return result

async def priority_async_until(events,event,payload=None):
    for token,entry in priority_async_candidates(events,event):
        if priority_async_claim(events,token,entry):
            result=await priority_async_invoke(entry[1],payload)
            if result is not None:return result
    return None

async def priority_async_settled(events,event,payload=None):
    results=[];errors={}
    for token,entry in priority_async_candidates(events,event):
        if priority_async_claim(events,token,entry):
            try:results.append((token,await priority_async_invoke(entry[1],payload)))
            except Exception as exc:errors[token]=type(exc).__name__
    return {"results":tuple(results),"errors":errors}

async def priority_async_timeout(events,event,payload=None,*,seconds):
    import asyncio,math
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=300:raise ValueError("Invalid timeout")
    async with asyncio.timeout(seconds):return await priority_async_dispatch(events,event,payload)

async def priority_async_authorized(events,event,payload=None,*,actor,authorize):
    if actor is None or not callable(authorize):raise PermissionError("Dispatch denied")
    if await priority_async_invoke(lambda p:authorize(actor,event,p),payload) is not True:raise PermissionError("Dispatch denied")
    return await priority_async_dispatch(events,event,payload)

def priority_async_service(events,event):
    priority_async_candidates(events,event)
    async def dispatch(payload=None):return await priority_async_dispatch(events,event,payload)
    return dispatch

async def priority_async_batch(events,rows,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid limit")
    rows=tuple(islice(rows,maximum+1))
    if len(rows)>maximum:raise ValueError("Batch too large")
    for event,_ in rows:priority_async_candidates(events,event)
    return tuple([await priority_async_dispatch(events,event,payload) for event,payload in rows])
