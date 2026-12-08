class QueuedListener:
    def __init__(self,queue,name,handler):
        if not isinstance(name,str) or not name or not callable(handler):raise ValueError("Invalid listener")
        self.queue,self.name=queue,name
        queue.register(name,handler)
    def dispatch(self,payload,*,session=None,delay=0):
        if type(delay) is not int or delay<0:raise ValueError("Invalid delay")
        return self.queue.dispatch(self.name,payload,session=session,delay=delay)
    def __call__(self,payload):
        return self.dispatch(payload)
