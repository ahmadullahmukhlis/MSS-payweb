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
