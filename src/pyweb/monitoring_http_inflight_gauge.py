from threading import Lock
class InFlight:
    def __init__(self):self.lock=Lock();self.active=0;self.peak=0
    def enter(self):
        with self.lock:
            self.active+=1
            self.peak=max(self.peak,self.active)
    def leave(self):
        with self.lock:
            if self.active<=0:raise RuntimeError("Unbalanced gauge")
            self.active-=1
    def snapshot(self):
        with self.lock:return {"active":self.active,"peak":self.peak}
class InFlightMiddleware:
    def __init__(self,app,*,gauge):self.app,self.gauge=app,gauge
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http":return await self.app(scope,receive,send)
        self.gauge.enter()
        try:await self.app(scope,receive,send)
        finally:self.gauge.leave()

def concurrency_limit(maximum):
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError('Invalid concurrency limit')
    return maximum

def gauge_try_enter(gauge,maximum):
    maximum=concurrency_limit(maximum)
    with gauge.lock:
        if gauge.active>=maximum:return False
        gauge.active+=1;gauge.peak=max(gauge.active,gauge.peak);return True

def gauge_headroom(gauge,maximum):
    return max(0,concurrency_limit(maximum)-gauge.snapshot()['active'])

def gauge_reset_peak(gauge):
    with gauge.lock:
        previous=gauge.peak;gauge.peak=gauge.active;return previous

def gauge_report(gauge,maximum):
    maximum=concurrency_limit(maximum);row=gauge.snapshot()
    return {**row,'maximum':maximum,'headroom':max(0,maximum-row['active']),'saturated':row['active']>=maximum}

def gauge_slot(gauge,maximum):
    from contextlib import contextmanager
    concurrency_limit(maximum)
    @contextmanager
    def slot():
        if not gauge_try_enter(gauge,maximum):raise RuntimeError('Concurrency budget exhausted')
        try:yield gauge
        finally:gauge.leave()
    return slot()

def overload_headers(retry_after):
    if type(retry_after) is not int or not 1<=retry_after<=3600:raise ValueError('Invalid retry delay')
    return [(b'content-type',b'application/json'),(b'cache-control',b'no-store'),(b'retry-after',str(retry_after).encode())]

def concurrency_middleware(app,*,gauge,maximum,retry_after=1):
    concurrency_limit(maximum);headers=overload_headers(retry_after)
    async def middleware(scope,receive,send):
        if scope['type']!='http':return await app(scope,receive,send)
        if not gauge_try_enter(gauge,maximum):
            await send({'type':'http.response.start','status':503,'headers':headers});await send({'type':'http.response.body','body':b'{"code":"overloaded"}' if scope.get('method')!='HEAD' else b''});return
        try:return await app(scope,receive,send)
        finally:gauge.leave()
    return middleware

def gauge_require_idle(gauge):
    row=gauge.snapshot()
    if row['active']:raise RuntimeError('Requests still active')
    return row

def gauge_saturation_ratio(gauge,maximum):
    maximum=concurrency_limit(maximum)
    return gauge.snapshot()['active']/maximum
