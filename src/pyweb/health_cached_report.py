"""Process-local health report snapshots with bounded freshness and coalescing."""
import asyncio
from copy import deepcopy
import math
import re
import time
from fastapi import APIRouter, Depends, HTTPException
from starlette.responses import JSONResponse
from .health_async_registry import AsyncHealthChecks, probe_timeout
from .orm_tools import sync_call
from starlette.concurrency import run_in_threadpool


class CachedHealthReport:
    """Only public application-wide probes, never request-specific checks.

    A fixed probe inventory is pinned at construction. Failed results expire
    independently from healthy results. Stale results are never served.
    """
    def __init__(self, checks, *, names=None, ttl=5, failure_ttl=1, deadline=10,
                 clock=time.monotonic):
        if not isinstance(checks,AsyncHealthChecks):raise TypeError("Expected async probes")
        for value in (ttl,failure_ttl):
            if type(value) not in (float,int) or not math.isfinite(value) or not 0<value<=60:
                raise ValueError("Invalid freshness policy")
        if failure_ttl>ttl or not callable(clock):raise ValueError("Invalid cache policy")
        self.checks=checks.subset(checks.names() if names is None else names)
        if not self.checks.names():raise ValueError("Empty probe inventory")
        self.ttl,self.failure_ttl=ttl,failure_ttl
        self.deadline=probe_timeout(deadline)
        self.clock=clock
        self._lock=asyncio.Lock()
        self._loop=None
        self._last=None
        self._snapshot=None
        self._expires=None

    def _bind(self):
        loop=asyncio.get_running_loop()
        if self._loop is None:self._loop=loop
        if self._loop is not loop:raise RuntimeError("Report belongs to another event loop")

    def _now(self):
        value=self.clock()
        if type(value) not in (int,float) or not math.isfinite(value) or self._last is not None and value<self._last:
            raise ValueError("Invalid report clock")
        self._last=value
        return value

    def _fresh(self, now):
        return self._snapshot is not None and now<self._expires

    async def report(self, *, force=False):
        self._bind()
        if type(force) is not bool:raise ValueError("Invalid refresh policy")
        async with self._lock:
            if not force and self._fresh(self._now()):
                return deepcopy(self._snapshot)
            self._snapshot=None
            self._expires=None
            # No detached task: cancellation aborts refresh and leaves no
            # apparently valid stale report.
            rows=await self.checks.run(deadline=self.deadline)
            ready=all(row["ok"] for row in rows.values() if row["critical"])
            value={"ready":ready,"checks":rows}
            until=self._now()+(self.ttl if all(row["ok"] for row in rows.values()) else self.failure_ttl)
            if not math.isfinite(until) or until<=self._last:raise ValueError("Invalid expiry")
            self._snapshot=value;self._expires=until
            return deepcopy(value)

    async def invalidate(self):
        self._bind()
        async with self._lock:
            self._snapshot=None;self._expires=None

    async def freshness(self):
        self._bind()
        async with self._lock:
            now=self._now()
            return {"fresh":self._fresh(now),"remaining":max(0,self._expires-now) if self._expires is not None else 0}

    async def ready(self):
        return (await self.report())["ready"]

    async def response(self, *, detailed=False):
        if type(detailed) is not bool:raise ValueError("Invalid detail policy")
        row=await self.report()
        result={"status":"ok" if row["ready"] else "unavailable"}
        if detailed:result["checks"]=row["checks"]
        return JSONResponse(result,status_code=200 if row["ready"] else 503,headers={"Cache-Control":"no-store"})

    def router(self, *, prefix="/health", current_user=None, authorize=None):
        if not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
        if (current_user is None)!=(authorize is None) or current_user is not None and not all(callable(f) for f in (current_user,authorize)):
            raise ValueError("Detailed route requires explicit policy")
        router=APIRouter(prefix=prefix)
        @router.get("/ready",include_in_schema=False)
        async def ready():return await self.response()
        @router.get("/live",include_in_schema=False)
        async def live():return JSONResponse({"status":"ok"},headers={"Cache-Control":"no-store"})
        if current_user is not None:
            @router.get("/details",include_in_schema=False)
            async def details(actor=Depends(current_user)):
                if actor is None or await run_in_threadpool(sync_call,authorize,actor) is not True:
                    raise HTTPException(403,"Denied",headers={"Cache-Control":"no-store"})
                return await self.response(detailed=True)
        return router
