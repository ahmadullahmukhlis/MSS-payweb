class JobPipeline:
    def __init__(self,handler,middleware=()):
        self.handler=handler
        self.middleware=tuple(middleware)
        if not callable(handler) or len(self.middleware)>32 or not all(callable(m) for m in self.middleware):raise ValueError("Invalid pipeline")
    def __call__(self,payload):
        def invoke(index,value):
            if index==len(self.middleware):return self.handler(value)
            return self.middleware[index](value,lambda next_value:invoke(index+1,next_value))
        return invoke(0,payload)
