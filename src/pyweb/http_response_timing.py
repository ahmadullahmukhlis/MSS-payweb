from time import perf_counter
class ResponseTimingMiddleware:
    def __init__(self, app):
        self.app=app
    async def __call__(self, scope, receive, send):
        if scope["type"]!="http":
            return await self.app(scope,receive,send)
        start=perf_counter()
        async def wrapped(message):
            if message["type"]=="http.response.start":
                elapsed=max(0,(perf_counter()-start)*1000)
                headers=list(message.get("headers",[]))
                headers.append((b"server-timing",f"app;dur={elapsed:.3f}".encode("ascii")))
                message={**message,"headers":headers}
            await send(message)
        await self.app(scope,receive,wrapped)


def timing_metric(name,duration_ms,*,description=None):
    import re,math
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}',name) or type(duration_ms) not in (int,float) or not math.isfinite(duration_ms) or not 0<=duration_ms<=1e12: raise ValueError('Invalid metric')
    if description is not None and (not isinstance(description,str) or len(description)>100 or any(not 32<=ord(c)<=126 or c in '\\"' for c in description)): raise ValueError('Invalid description')
    return f'{name};dur={duration_ms:.3f}'+(f';desc="{description}"' if description is not None else '')


def timing_header(metrics):
    from itertools import islice
    rows=tuple(islice(metrics,101))
    if len(rows)>100: raise ValueError('Metric budget exceeded')
    return ', '.join(timing_metric(name,duration) for name,duration in rows)


def append_timing(response,name,duration_ms,**options):
    value=timing_metric(name,duration_ms,**options);response.headers.append('Server-Timing',value)
    return response


def elapsed_ms(start,end):
    import math
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in (start,end)) or end<start: raise ValueError('Invalid clock')
    result=(end-start)*1000
    if not math.isfinite(result): raise ValueError('Invalid duration')
    return result


def timed_call(callback,*args,clock=perf_counter,**kwargs):
    from .orm_tools import sync_call
    if not callable(callback) or not callable(clock): raise TypeError('Expected callbacks')
    start=clock();result=sync_call(callback,*args,**kwargs)
    return result,elapsed_ms(start,clock())


def timing_summary(metrics):
    from math import fsum
    rows=tuple(metrics)
    if len(rows)>100 or len({name for name,_ in rows})!=len(rows): raise ValueError('Invalid metric inventory')
    for name,duration in rows: timing_metric(name,duration)
    return {'count':len(rows),'total_ms':fsum(v for _,v in rows),'metrics':dict(rows)}


def timing_budget(metrics,*,maximum_ms):
    timing_metric('budget',maximum_ms);summary=timing_summary(metrics)
    return {**summary,'within_budget':summary['total_ms']<=maximum_ms}


def timing_context(name,collector,*,clock=perf_counter):
    from contextlib import contextmanager
    if not callable(collector) or not callable(clock): raise TypeError('Expected callbacks')
    timing_metric(name,0)
    @contextmanager
    def scope():
        start=clock()
        try: yield
        finally: collector(name,elapsed_ms(start,clock()))
    return scope()


def install_response_timing(app):
    app.add_middleware(ResponseTimingMiddleware)
    return app


def timed_response(response,metrics):
    value=timing_header(metrics)
    if value: response.headers.append('Server-Timing',value)
    return response

def timing_metrics_from_mapping(values):
    from collections.abc import Mapping
    if not isinstance(values,Mapping) or len(values)>100: raise ValueError("Invalid metrics")
    rows=tuple(values.items())
    timing_summary(rows)
    return rows

def timing_merge(left,right):
    a=dict(timing_metrics_from_mapping(left));b=dict(timing_metrics_from_mapping(right))
    if a.keys() & b.keys(): raise ValueError("Duplicate timing metric")
    return dict(timing_metrics_from_mapping({**a,**b}))

def timing_select(metrics,*names):
    rows=dict(timing_metrics_from_mapping(metrics))
    return {k:rows[k] for k in names if k in rows}

def timing_exceeded(metrics,budgets):
    values=dict(timing_metrics_from_mapping(metrics))
    limits=dict(timing_metrics_from_mapping(budgets))
    if not limits.keys()<=values.keys(): raise ValueError("Unknown budget metric")
    return tuple(k for k,v in limits.items() if values[k]>v)

async def timed_async_call(callback,*args,clock=perf_counter,**kwargs):
    from inspect import isawaitable
    if not callable(callback) or not callable(clock): raise TypeError("Expected callbacks")
    start=clock()
    result=callback(*args,**kwargs)
    if not isawaitable(result): raise TypeError("Expected awaitable")
    value=await result
    return value,elapsed_ms(start,clock())

def timing_message(message,metrics):
    if message.get("type")!="http.response.start": return message
    raw=timing_header(timing_metrics_from_mapping(metrics))
    return {**message,"headers":list(message.get("headers",[]))+([(b"server-timing",raw.encode("ascii"))] if raw else [])}

def timing_metric_report(metrics):
    rows=timing_metrics_from_mapping(metrics)
    total=timing_summary(rows)["total_ms"]
    return tuple({"name":k,"duration_ms":v,"share":v/total if total else 0} for k,v in rows)

def timing_with_threshold(metrics,threshold):
    timing_metric("threshold",threshold)
    return {k:v for k,v in timing_metrics_from_mapping(metrics) if v>=threshold}

def timing_clock_record(name,start,end):
    duration=elapsed_ms(start,end)
    timing_metric(name,duration)
    return {name:duration}

def timing_install_metrics(app,collect):
    from .orm_tools import sync_call
    if not callable(app) or not callable(collect): raise TypeError("Expected callbacks")
    async def wrapped(scope,receive,send):
        if scope.get("type")!="http": return await app(scope,receive,send)
        async def observed(message):
            if message.get("type")=="http.response.start":
                message=timing_message(message,sync_call(collect,scope))
            await send(message)
        return await app(scope,receive,observed)
    return wrapped
