from itertools import islice

class JobPipeline:
    def __init__(self,handler,middleware=(),*,single_use=False):
        if not callable(handler) or type(single_use) is not bool or isinstance(middleware,(str,bytes)):raise ValueError("Invalid pipeline")
        self.middleware=tuple(islice(middleware,33))
        if len(self.middleware)>32 or not all(callable(m) for m in self.middleware):raise ValueError("Invalid pipeline")
        self.handler,self.single_use=handler,single_use
    def __call__(self,payload):
        def invoke(index,value):
            if index==len(self.middleware):return self.handler(value)
            used=False
            active=True
            def proceed(next_value):
                nonlocal used
                if self.single_use and (used or not active):raise RuntimeError("Middleware continuation already consumed or expired")
                used=True
                return invoke(index+1,next_value)
            try:return self.middleware[index](value,proceed)
            finally:active=False
        return invoke(0,payload)
