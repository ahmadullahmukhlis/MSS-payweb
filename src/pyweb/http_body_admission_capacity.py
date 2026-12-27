"""Limit simultaneous buffered request bodies on opted-in HTTP routes."""
import asyncio
from starlette.responses import JSONResponse
from .http_body_deadline import intake_routes, intake_admission
from .http_request_size_limit import replay_body


class BodyAdmissionCapacity:
    def __init__(self, app, *, routes, max_active=16, max_reserved_bytes=16777216,
                 retry_after=1):
        if not callable(app):
            raise TypeError("Expected ASGI application")
        if type(max_active) is not int or not 1<=max_active<=10000:
            raise ValueError("Invalid intake concurrency")
        if type(max_reserved_bytes) is not int or not 1<=max_reserved_bytes<=1073741824:
            raise ValueError("Invalid aggregate intake budget")
        if type(retry_after) is not int or not 1<=retry_after<=3600:
            raise ValueError("Invalid retry interval")
        self.app=app
        self.routes=intake_routes(routes)
        if not self.routes or any(p["max_bytes"]>max_reserved_bytes for p in self.routes.values()):
            raise ValueError("Route exceeds aggregate budget")
        self.max_active=max_active
        self.max_reserved_bytes=max_reserved_bytes
        self.retry_after=retry_after
        self._active=0
        self._reserved=0
        self._rejected=0
        self._admitted=0
        self._completed=0
        self._peak_active=0
        self._peak_reserved=0
        self._loop=None

    def statistics(self):
        return {"active":self._active,"reserved_bytes":self._reserved,
                "rejected":self._rejected,"admitted":self._admitted,"completed":self._completed,
                "peak_active":self._peak_active,"peak_reserved_bytes":self._peak_reserved,
                "remaining_active":self.max_active-self._active,
                "remaining_bytes":self.max_reserved_bytes-self._reserved,"max_active":self.max_active,
                "max_reserved_bytes":self.max_reserved_bytes}

    async def __call__(self,scope,receive,send):
        if scope.get("type")!="http":
            return await self.app(scope,receive,send)
        policy=self.routes.get((scope.get("method"),scope.get("path")))
        if policy is None:
            return await self.app(scope,receive,send)
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:
            raise RuntimeError("Intake middleware must use one event loop")
        reserved=policy["max_bytes"]
        if self._active>=self.max_active or self._reserved+reserved>self.max_reserved_bytes:
            self._rejected+=1
            response=JSONResponse({"detail":"Request intake busy"},status_code=503,
                headers={"Cache-Control":"no-store","Retry-After":str(self.retry_after)})
            return await response(scope,receive,send)
        # Reserve worst-case body size until the application finishes using it.
        self._active+=1
        self._reserved+=reserved
        self._admitted+=1
        self._peak_active=max(self._peak_active,self._active)
        self._peak_reserved=max(self._peak_reserved,self._reserved)
        try:
            body,error=await intake_admission(scope,receive,policy)
            if error is not None:
                return await error(scope,receive,send)
            if body is not None:
                return await self.app(scope,replay_body(body,receive),send)
        finally:
            self._active-=1
            self._reserved-=reserved
            self._completed+=1


def install_body_admission_capacity(app, **policy):
    app.add_middleware(BodyAdmissionCapacity, **policy)
    return app
