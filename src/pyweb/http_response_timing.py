from time import perf_counter
class ResponseTimingMiddleware:
    def __init__(self, app, *, clock=perf_counter, name="app", enabled=True):
        if not callable(app) or not callable(clock) or type(enabled) is not bool:
            raise ValueError("Invalid response timing policy")
        timing_metric(name,0)
        self.app,self.clock,self.name,self.enabled=app,clock,name,enabled

    def stamp(self):
        try:
            from math import isfinite
            value=self.clock()
            return value if type(value) in (int,float) and isfinite(value) else None
        except Exception:
            return None

    async def __call__(self, scope, receive, send):
        if scope["type"]!="http" or not self.enabled:
            return await self.app(scope,receive,send)
        start=self.stamp()
        recorded=False
        async def wrapped(message):
            nonlocal recorded
            if message["type"]=="http.response.start" and not recorded:
                recorded=True
                end=self.stamp()
                if start is not None and end is not None:
                    try:
                        metric=timing_metric(self.name,elapsed_ms(start,end)).encode("ascii")
                    except (ValueError,OverflowError):
                        metric=None
                    if metric is not None:
                        message={**message,"headers":[*message.get("headers",[]),(b"server-timing",metric)]}
            await send(message)
        return await self.app(scope,receive,wrapped)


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
    from itertools import islice
    rows=tuple(islice(metrics,101))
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


def install_response_timing(app,**options):
    app.add_middleware(ResponseTimingMiddleware,**options)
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

def timing_slo_policy(budgets,*,maximum_total):
    limits=dict(timing_metrics_from_mapping(budgets));timing_metric('total',maximum_total)
    return {'budgets':limits,'maximum_total':maximum_total}

def timing_slo_report(metrics,policy):
    p=timing_slo_policy(**policy);rows=dict(timing_metrics_from_mapping(metrics));summary=timing_summary(rows.items());missing=tuple(sorted(p['budgets'].keys()-rows.keys()));over=tuple(k for k,v in p['budgets'].items() if k in rows and rows[k]>v)
    return {**summary,'missing':missing,'exceeded':over,'ready':not missing and not over and summary['total_ms']<=p['maximum_total']}

def timing_slo_require(metrics,policy):
    r=timing_slo_report(metrics,policy)
    if not r['ready']:raise RuntimeError('Timing SLO failed')
    return r

def timing_slo_fleet(metrics,policies):
    if not isinstance(metrics,dict) or not isinstance(policies,dict) or metrics.keys()!=policies.keys() or len(metrics)>100:raise ValueError('Invalid inventory')
    return {k:timing_slo_report(v,policies[k]) for k,v in metrics.items()}

def timing_slo_gate(metrics,policies):
    report=timing_slo_fleet(metrics,policies)
    if any(not v['ready'] for v in report.values()):raise RuntimeError('Timing fleet failed')
    return report

def timing_delta(before,after):
    a,b=(dict(timing_metrics_from_mapping(v)) for v in (before,after))
    return {k:b[k]-a[k] for k in sorted(a.keys()&b.keys())}

def timing_require_regression_budget(before,after,budget):
    timing_metric('budget',budget);a,b=(dict(timing_metrics_from_mapping(v)) for v in (before,after))
    if a.keys()!=b.keys() or any(v>budget for v in timing_delta(a,b).values()):raise RuntimeError('Timing regression')
    return b

def timing_policy_digest(policy):
    import hashlib,json
    return hashlib.sha256(json.dumps(timing_slo_policy(**policy),sort_keys=True).encode()).hexdigest()

def timing_policy_verify(policy,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(timing_policy_digest(policy),digest):raise ValueError('Policy mismatch')
    return timing_slo_policy(**policy)

def timing_checked_response(response,metrics,policy):
    timing_slo_require(metrics,policy)
    return timed_response(response,timing_metrics_from_mapping(metrics))

from contextvars import ContextVar
from contextlib import contextmanager,asynccontextmanager
_timing_scope=ContextVar("pyweb_timing_scope",default=None)

class RequestTimings:
    def __init__(self,*,maximum=100):
        if type(maximum) is not int or not 1<=maximum<=100:raise ValueError("Invalid timing capacity")
        self.maximum=maximum
        self._metrics={}
        self._closed=False
    def add(self,name,duration):
        if self._closed:raise RuntimeError("Timing scope closed")
        timing_metric(name,duration)
        if name in self._metrics or len(self._metrics)>=self.maximum:raise ValueError("Duplicate metric or capacity exceeded")
        self._metrics[name]=duration
    def snapshot(self):
        return dict(self._metrics)
    def close(self):
        self._closed=True

def current_timings():
    collector=_timing_scope.get()
    if collector is None or collector._closed:raise RuntimeError("No active timing scope")
    return collector

@contextmanager
def request_timing_scope(*,maximum=100):
    collector=RequestTimings(maximum=maximum)
    token=_timing_scope.set(collector)
    try:yield collector
    finally:
        collector.close()
        _timing_scope.reset(token)

def record_timing(name,duration):
    current_timings().add(name,duration)

@contextmanager
def measure_timing(name,*,clock=perf_counter):
    collector=current_timings()
    timing_metric(name,0)
    start=clock()
    try:yield
    finally:collector.add(name,elapsed_ms(start,clock()))

@asynccontextmanager
async def measure_async_timing(name,*,clock=perf_counter):
    with measure_timing(name,clock=clock):yield

class RequestTimingCollectorMiddleware:
    def __init__(self,app,*,maximum=100,enabled=True):
        if not callable(app) or type(enabled) is not bool:raise ValueError("Invalid timing policy")
        RequestTimings(maximum=maximum)
        self.app,self.maximum,self.enabled=app,maximum,enabled
    async def __call__(self,scope,receive,send):
        if not self.enabled or scope.get("type")!="http":return await self.app(scope,receive,send)
        with request_timing_scope(maximum=self.maximum) as collector:
            async def wrapped(message):
                await send(timing_message(message,collector.snapshot()))
            return await self.app(scope,receive,wrapped)

def install_request_timing_collector(app,**options):
    app.add_middleware(RequestTimingCollectorMiddleware,**options)
    return app
