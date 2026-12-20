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
