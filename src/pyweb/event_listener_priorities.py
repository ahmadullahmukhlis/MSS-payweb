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
    def dispatch(self,event,payload=None):
        with self._lock:
            listeners=sorted(((token,entry) for token,entry in self._listeners.items() if entry[0]==event),key=lambda item:(-item[1][2],item[0]))
            for token,entry in listeners:
                if entry[3]:self._listeners.pop(token,None)
        return [entry[1](payload) for _,entry in listeners]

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
