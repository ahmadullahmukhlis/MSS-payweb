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
