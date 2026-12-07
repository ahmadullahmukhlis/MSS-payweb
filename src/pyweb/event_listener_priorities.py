from threading import RLock

class PriorityEvents:
    def __init__(self):
        self._lock=RLock()
        self._listeners={}
        self._next=0
    def listen(self,event,listener,*,priority=0,once=False):
        if not isinstance(event,str) or not event or not callable(listener) or type(priority) is not int or type(once) is not bool:
            raise ValueError("Invalid listener")
        with self._lock:
            self._next+=1
            token=self._next
            self._listeners[token]=(event,listener,priority,once)
            return token
    def remove(self,token):
        with self._lock: return self._listeners.pop(token,None) is not None
    def dispatch(self,event,payload=None):
        with self._lock:
            listeners=sorted(((token,entry) for token,entry in self._listeners.items() if entry[0]==event),key=lambda item:(-item[1][2],item[0]))
            for token,entry in listeners:
                if entry[3]: self._listeners.pop(token,None)
        return [entry[1](payload) for _,entry in listeners]
