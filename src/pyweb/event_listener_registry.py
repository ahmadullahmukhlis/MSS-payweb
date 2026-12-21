from collections import defaultdict
class ListenerRegistry:
    def __init__(self): self._listeners=defaultdict(list)
    def add(self,event,listener,*,priority=0):
        if not isinstance(event,str) or not event or not callable(listener) or type(priority) is not int: raise ValueError("Invalid listener")
        if any(fn is listener for _,fn in self._listeners[event]): raise ValueError("Duplicate listener")
        self._listeners[event].append((priority,listener))
    def listeners(self,event):
        return tuple(fn for _,fn in sorted(self._listeners.get(event,()),key=lambda x:-x[0]))
    def remove(self,event,listener):
        rows=self._listeners.get(event,[])
        for i,(_,fn) in enumerate(rows):
            if fn is listener: del rows[i]; return True
        return False
    def dispatch(self,event,payload):
        return tuple(fn(payload) for fn in self.listeners(event))

    def names(self):
        return tuple(k for k,rows in self._listeners.items() if rows)

    def count(self,event):
        return len(self._listeners.get(event,()))

    def has(self,event,listener):
        return any(fn is listener for _,fn in self._listeners.get(event,()))

    def priorities(self,event):
        return tuple(p for p,_ in sorted(self._listeners.get(event,()),key=lambda row:-row[0]))

    def reprioritize(self,event,listener,priority):
        if type(priority) is not int: raise ValueError('Invalid priority')
        rows=self._listeners.get(event,[])
        for i,(_,fn) in enumerate(rows):
            if fn is listener: rows[i]=(priority,fn);return True
        return False

    def forget(self,event):
        return len(self._listeners.pop(event,()))

    def clear(self):
        count=sum(map(len,self._listeners.values()))
        self._listeners.clear()
        return count

    def dispatch_until(self,event,payload):
        from .orm_tools import sync_call
        for fn in self.listeners(event):
            result=sync_call(fn,payload)
            if result is not None: return result
        return None

    def dispatch_settled(self,event,payload):
        from .orm_tools import sync_call
        results=[];errors={}
        for index,fn in enumerate(self.listeners(event)):
            try: results.append((index,sync_call(fn,payload)))
            except Exception as exc: errors[index]=exc
        return {'results':tuple(results),'errors':errors}

    def add_if_missing(self,event,listener,*,priority=0):
        if self.has(event,listener): return False
        self.add(event,listener,priority=priority)
        return True

    def total_count(self):
        return sum(len(rows) for rows in self._listeners.values())

    def has_event(self,event):
        return self.count(event)>0

    def listener_events(self,listener):
        if not callable(listener): raise TypeError('Expected listener')
        return tuple(event for event in self.names() if self.has(event,listener))

    def listener_priority(self,event,listener):
        for priority,fn in self._listeners.get(event,()):
            if fn is listener: return priority
        raise KeyError('Listener not registered')

    def catalog(self):
        return {name:self.priorities(name) for name in self.names()}

    def remove_listener(self,listener):
        if not callable(listener): raise TypeError('Expected listener')
        return sum(self.remove(event,listener) for event in self.names())

    def forget_many(self,events):
        if not isinstance(events,(tuple,list)) or len(events)>100 or any(not isinstance(e,str) or not e for e in events): raise ValueError('Invalid event selection')
        return {event:self.forget(event) for event in dict.fromkeys(events)}

    def add_many(self,event,entries):
        if not isinstance(entries,(tuple,list)) or not 1<=len(entries)<=100 or not isinstance(event,str) or not event: raise ValueError('Invalid listener batch')
        if any(not isinstance(row,(list,tuple)) or len(row)!=2 or not callable(row[0]) or type(row[1]) is not int for row in entries): raise ValueError('Invalid listener entry')
        if len({id(fn) for fn,_ in entries})!=len(entries) or any(self.has(event,fn) for fn,_ in entries): raise ValueError('Duplicate listener')
        for fn,priority in entries: self.add(event,fn,priority=priority)
        return self

    def dispatch_if(self,condition,event,payload):
        if type(condition) is not bool: raise TypeError('Expected boolean condition')
        from .orm_tools import sync_call
        return tuple(sync_call(fn,payload) for fn in self.listeners(event)) if condition else ()

    def dispatch_many(self,entries):
        if not isinstance(entries,(list,tuple)) or len(entries)>100 or any(not isinstance(e,(list,tuple)) or len(e)!=2 or not isinstance(e[0],str) or not e[0] for e in entries): raise ValueError('Invalid event batch')
        return tuple(self.dispatch_if(True,event,payload) for event,payload in entries)
