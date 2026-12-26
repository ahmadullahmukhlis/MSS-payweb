"""Process-local health report snapshots with bounded freshness and coalescing."""
import asyncio
from copy import deepcopy
import math
import re
import time
from fastapi import APIRouter, Depends, HTTPException, Query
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
        self._checks=checks.subset(checks.names() if names is None else names)
        if not self._checks.names():raise ValueError("Empty probe inventory")
        self.ttl,self.failure_ttl=ttl,failure_ttl
        self.deadline=probe_timeout(deadline)
        self.clock=clock
        self._lock=asyncio.Lock()
        self._loop=None
        self._last=None
        self._snapshot=None
        self._expires=None
        self._created=None
        self._generation=0
        self._revision=0
        self._hits=0
        self._refreshes=0
        self._failures=0
        self._invalidations=0

    @property
    def checks(self):
        """Return an independent registry, not the live probe inventory."""
        return self._checks.subset(self._checks.names())

    def names(self):
        return self._checks.names()

    def catalog(self):
        return self._checks.catalog()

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
            now=self._now()
            if not force and self._fresh(now):
                self._hits+=1
                return deepcopy(self._snapshot)
            return await self._refresh_locked()

    async def _refresh_locked(self):
        # The revision changes even when refresh fails: the previous review
        # must no longer authorize a mutation of the cleared snapshot.
        self._now()
        self._revision+=1
        self._snapshot=None
        self._expires=None
        self._created=None
        self._refreshes+=1
        try:
            rows=await self._checks.run(deadline=self.deadline)
            ready=all(row["ok"] for row in rows.values() if row["critical"])
            value={"ready":ready,"checks":rows}
            created=self._now()
            until=created+(self.ttl if all(row["ok"] for row in rows.values()) else self.failure_ttl)
            if not math.isfinite(until) or until<=self._last:raise ValueError("Invalid expiry")
        except BaseException:
            self._failures+=1
            raise
        self._snapshot=value;self._expires=until;self._created=created
        self._generation+=1
        return deepcopy(value)

    async def invalidate(self):
        self._bind()
        async with self._lock:
            self._snapshot=None;self._expires=None;self._created=None
            self._invalidations+=1
            self._revision+=1

    async def freshness(self):
        self._bind()
        async with self._lock:
            now=self._now()
            return {"fresh":self._fresh(now),"remaining":max(0,self._expires-now) if self._expires is not None else 0}

    async def snapshot_status(self):
        """Metadata only; never returns an expired probe result."""
        self._bind()
        async with self._lock:
            now=self._now()
            return {"generation":self._generation,"revision":self._revision,"fresh":self._fresh(now),
                    "age":None if self._created is None else now-self._created,
                    "remaining":0 if self._expires is None else max(0,self._expires-now),
                    "hits":self._hits,"refreshes":self._refreshes,
                    "refresh_errors":self._failures,"invalidations":self._invalidations}

    async def summary(self,*,force=False):
        row=await self.report(force=force)
        checks=row["checks"]
        return {"ready":row["ready"],"total":len(checks),
                "passed":sum(v["ok"] for v in checks.values()),
                "failed":tuple(n for n,v in checks.items() if not v["ok"]),
                "critical_failed":tuple(n for n,v in checks.items() if v["critical"] and not v["ok"])}

    async def ready(self):
        return (await self.report())["ready"]

    async def response(self, *, detailed=False):
        if type(detailed) is not bool:raise ValueError("Invalid detail policy")
        row=await self.report()
        result={"status":"ok" if row["ready"] else "unavailable"}
        if detailed:result["checks"]=row["checks"]
        return JSONResponse(result,status_code=200 if row["ready"] else 503,headers={"Cache-Control":"no-store"})

    def router(self, *, prefix="/health", current_user=None, authorize=None, authorize_admin=None):
        if not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
        if (current_user is None)!=(authorize is None) or current_user is not None and not all(callable(f) for f in (current_user,authorize)):
            raise ValueError("Detailed route requires explicit policy")
        if authorize_admin is not None and (current_user is None or not callable(authorize_admin)):
            raise ValueError("Administrative routes require explicit policy")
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
        if authorize_admin is not None:
            async def require(actor,action):
                if actor is None or await run_in_threadpool(sync_call,authorize_admin,actor,action) is not True:
                    raise HTTPException(403,"Denied",headers={"Cache-Control":"no-store"})
            @router.get("/cache-status",include_in_schema=False)
            async def cache_status(actor=Depends(current_user)):
                await require(actor,"status")
                return JSONResponse(await self.snapshot_status(),headers={"Cache-Control":"no-store"})
            @router.get("/cache-review",include_in_schema=False)
            async def cache_review(actor=Depends(current_user)):
                await require(actor,"status")
                return JSONResponse(await self.review(),headers={"Cache-Control":"no-store"})

            @router.post("/refresh-reviewed",include_in_schema=False)
            async def refresh_reviewed(revision:int=Query(...,ge=0,le=2**53-1),actor=Depends(current_user)):
                await require(actor,"refresh")
                row=await self.refresh_reviewed(revision)
                return JSONResponse(row,status_code=409 if not row["applied"] else 200 if row["ready"] else 503,
                                    headers={"Cache-Control":"no-store"})

            @router.post("/invalidate-reviewed",include_in_schema=False)
            async def invalidate_reviewed(revision:int=Query(...,ge=0,le=2**53-1),actor=Depends(current_user)):
                await require(actor,"invalidate")
                row=await self.invalidate_reviewed(revision)
                return JSONResponse(row,status_code=200 if row["applied"] else 409,headers={"Cache-Control":"no-store"})

            @router.post("/refresh",include_in_schema=False)
            async def refresh(actor=Depends(current_user)):
                await require(actor,"refresh")
                row=await self.report(force=True)
                return JSONResponse({"status":"ok" if row["ready"] else "unavailable"},
                    status_code=200 if row["ready"] else 503,headers={"Cache-Control":"no-store"})
            @router.post("/invalidate",include_in_schema=False)
            async def invalidate(actor=Depends(current_user)):
                await require(actor,"invalidate")
                await self.invalidate()
                return JSONResponse({"invalidated":True},headers={"Cache-Control":"no-store"})
        return router

    @staticmethod
    def _review_revision(revision):
        if type(revision) is not int or not 0<=revision<=2**53-1:raise ValueError("Invalid health revision")
        return revision

    async def review(self):
        """Metadata-only review, without running probes or returning stale data."""
        self._bind()
        async with self._lock:
            now=self._now()
            return {"revision":self._revision,"generation":self._generation,
                    "fresh":self._fresh(now),"remaining":0 if self._expires is None else max(0,self._expires-now)}

    async def peek(self):
        """Return a fresh isolated snapshot without triggering a probe."""
        self._bind()
        async with self._lock:
            if not self._fresh(self._now()):return None
            return {"revision":self._revision,"generation":self._generation,
                    "report":deepcopy(self._snapshot)}

    async def refresh_reviewed(self,revision):
        """Refresh only if the reviewed process-local revision is unchanged."""
        revision=self._review_revision(revision)
        self._bind()
        async with self._lock:
            self._now()
            if self._revision!=revision:return {"applied":False,"revision":self._revision}
            row=await self._refresh_locked()
            return {"applied":True,"revision":self._revision,"generation":self._generation,"ready":row["ready"]}

    async def invalidate_reviewed(self,revision):
        revision=self._review_revision(revision)
        self._bind()
        async with self._lock:
            self._now()
            if self._revision!=revision:return {"applied":False,"revision":self._revision}
            self._snapshot=None;self._expires=None;self._created=None
            self._invalidations+=1;self._revision+=1
            return {"applied":True,"revision":self._revision}
