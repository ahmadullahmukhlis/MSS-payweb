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
