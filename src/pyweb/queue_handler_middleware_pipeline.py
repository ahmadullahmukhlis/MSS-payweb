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

def validate_middleware(items):
    from itertools import islice
    rows=tuple(islice(items,33))
    if len(rows)>32 or any(not callable(m) for m in rows):raise ValueError("Invalid middleware")
    return rows

def compose_pipeline(handler,*middleware):
    return JobPipeline(handler,validate_middleware(middleware))

def extend_pipeline(pipeline,*middleware):
    return compose_pipeline(pipeline.handler,*pipeline.middleware,*middleware)

def conditional_middleware(predicate,middleware):
    if not callable(predicate) or not callable(middleware):raise TypeError("Callbacks required")
    def run(payload,next_call):
        decision=predicate(payload)
        if type(decision) is not bool:raise ValueError("Invalid predicate")
        return middleware(payload,next_call) if decision else next_call(payload)
    return run

def single_continuation(middleware):
    if not callable(middleware):raise TypeError("Middleware required")
    def run(payload,next_call):
        called=False
        def proceed(value):
            nonlocal called
            if called:raise RuntimeError("Continuation already called")
            called=True
            return next_call(value)
        return middleware(payload,proceed)
    return run

def guarded_pipeline(handler,*middleware):
    return compose_pipeline(handler,*(single_continuation(m) for m in validate_middleware(middleware)))

def authorize_middleware(authorize):
    if not callable(authorize):raise TypeError("Authorization required")
    def run(payload,next_call):
        if authorize(payload) is not True:raise PermissionError("Job denied")
        return next_call(payload)
    return run

def transform_middleware(transform):
    if not callable(transform):raise TypeError("Transform required")
    return lambda payload,next_call:next_call(transform(payload))

def result_middleware(transform):
    if not callable(transform):raise TypeError("Transform required")
    return lambda payload,next_call:transform(next_call(payload))

def pipeline_report(pipeline):
    return {"middleware_count":len(validate_middleware(pipeline.middleware)),"handler_callable":callable(pipeline.handler)}
