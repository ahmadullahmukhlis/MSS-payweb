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

    def append(self,*middleware):
        return JobPipeline(self.handler,(*self.middleware,*middleware),single_use=self.single_use)

    def prepend(self,*middleware):
        return JobPipeline(self.handler,(*middleware,*self.middleware),single_use=self.single_use)

    def without(self,middleware):
        return JobPipeline(self.handler,tuple(m for m in self.middleware if m is not middleware),single_use=self.single_use)

    def with_handler(self,handler):
        return JobPipeline(handler,self.middleware,single_use=self.single_use)

    def strict(self):
        return JobPipeline(self.handler,self.middleware,single_use=True)

    def when(self,condition,*middleware):
        if type(condition) is not bool: raise TypeError('Expected boolean')
        return self.append(*middleware) if condition else self

    def count(self):
        return len(self.middleware)

    def tap(self,callback):
        from .orm_tools import sync_call
        if not callable(callback): raise TypeError('Expected callback')
        def step(value,proceed):
            sync_call(callback,value);return proceed(value)
        return self.append(step)

    def recover(self,exceptions,callback):
        from .orm_tools import sync_call
        if not isinstance(exceptions,tuple) or not exceptions or any(not isinstance(e,type) or not issubclass(e,Exception) for e in exceptions) or not callable(callback): raise TypeError('Invalid recovery')
        def step(value,proceed):
            try: return proceed(value)
            except exceptions as exc: return sync_call(callback,exc)
        return self.prepend(step)

    def run_many(self,payloads,*,maximum=100):
        from .orm_tools import sync_call
        if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch limit')
        rows=tuple(islice(payloads,maximum+1))
        if len(rows)>maximum: raise ValueError('Batch exceeds budget')
        return tuple(sync_call(self,row) for row in rows)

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

async def async_pipeline_call(fn,*args):
    import inspect
    if not callable(fn): raise TypeError('Expected callback')
    value=fn(*args)
    return await value if inspect.isawaitable(value) else value

def async_pipeline(handler,*middleware):
    rows=validate_middleware(middleware)
    if not callable(handler): raise TypeError('Expected handler')
    async def run(payload):
        async def invoke(index,value):
            if index==len(rows): return await async_pipeline_call(handler,value)
            active=True;used=False
            async def proceed(next_value):
                nonlocal used
                if used or not active: raise RuntimeError('Continuation consumed or expired')
                used=True;return await invoke(index+1,next_value)
            try: return await async_pipeline_call(rows[index],value,proceed)
            finally: active=False
        return await invoke(0,payload)
    return run

def async_transform_middleware(transform):
    if not callable(transform): raise TypeError('Expected transform')
    async def run(payload,proceed): return await proceed(await async_pipeline_call(transform,payload))
    return run

def async_result_middleware(transform):
    if not callable(transform): raise TypeError('Expected transform')
    async def run(payload,proceed): return await async_pipeline_call(transform,await proceed(payload))
    return run

def async_authorize_middleware(authorize):
    if not callable(authorize): raise TypeError('Expected authorize callback')
    async def run(payload,proceed):
        if await async_pipeline_call(authorize,payload) is not True: raise PermissionError('Job denied')
        return await proceed(payload)
    return run

def async_conditional_middleware(predicate,middleware):
    if not callable(predicate) or not callable(middleware): raise TypeError('Expected callbacks')
    async def run(payload,proceed):
        choice=await async_pipeline_call(predicate,payload)
        if type(choice) is not bool: raise ValueError('Invalid predicate')
        return await async_pipeline_call(middleware,payload,proceed) if choice else await proceed(payload)
    return run

def async_tap_middleware(callback):
    if not callable(callback): raise TypeError('Expected callback')
    async def run(payload,proceed):
        await async_pipeline_call(callback,payload);return await proceed(payload)
    return run

def async_recovery_middleware(exceptions,callback):
    if not isinstance(exceptions,tuple) or not exceptions or any(not isinstance(v,type) or not issubclass(v,Exception) for v in exceptions) or not callable(callback): raise ValueError('Invalid recovery')
    async def run(payload,proceed):
        try: return await proceed(payload)
        except exceptions as exc: return await async_pipeline_call(callback,exc)
    return run

async def async_pipeline_batch(pipeline,payloads,*,maximum=100):
    if not callable(pipeline) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch')
    rows=tuple(islice(payloads,maximum+1))
    if len(rows)>maximum: raise ValueError('Batch budget exceeded')
    return tuple([await async_pipeline_call(pipeline,v) for v in rows])

async def async_pipeline_outcomes(pipeline,payloads,*,maximum=100):
    if not callable(pipeline) or type(maximum) is not int or not 1<=maximum<=1000: raise ValueError('Invalid batch')
    rows=tuple(islice(payloads,maximum+1))
    if len(rows)>maximum: raise ValueError('Batch budget exceeded')
    result=[]
    for i,v in enumerate(rows):
        try: value=await async_pipeline_call(pipeline,v)
        except Exception as exc: result.append({'index':i,'ok':False,'error_type':type(exc).__name__})
        else: result.append({'index':i,'ok':True,'result':value})
    return tuple(result)
