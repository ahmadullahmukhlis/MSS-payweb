import asyncio
import inspect
import math
import re
from starlette.responses import JSONResponse

def probe_name(name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}",name):raise ValueError("Invalid probe name")
    return name

def probe_timeout(seconds):
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=60:raise ValueError("Invalid probe timeout")
    return float(seconds)

class AsyncHealthChecks:
    def __init__(self,*,concurrency=8):
        if type(concurrency) is not int or not 1<=concurrency<=32:raise ValueError("Invalid concurrency")
        self.concurrency=concurrency
        self._checks={}
    def register(self,name,callback,*,critical=True,timeout=3):
        name=probe_name(name)
        if name in self._checks or len(self._checks)>=100 or not callable(callback) or type(critical) is not bool:raise ValueError("Invalid probe")
        self._checks[name]=(callback,critical,probe_timeout(timeout))
        return self
    def remove(self,name):
        return self._checks.pop(probe_name(name),None) is not None
    async def _evaluate(self,spec):
        callback,critical,timeout=spec
        try:
            timer=asyncio.timeout(timeout)
            async with timer:
                result=callback()
                if not inspect.isawaitable(result):raise TypeError("Expected async probe")
                ok=await result is True
            if timer.expired():ok=False
        except Exception:ok=False
        return {"ok":ok,"critical":critical}
    async def run_one(self,name):
        return await self._evaluate(self._checks[probe_name(name)])
    async def run(self,names=None,*,deadline=None):
        from itertools import islice
        names=self.require_names(tuple(self._checks) if names is None else names)
        if deadline is not None:deadline=probe_timeout(deadline)
        # Pin callbacks and criticality before yielding to any probe.
        selected={name:self._checks[name] for name in names}
        sem=asyncio.Semaphore(self.concurrency)
        report={}
        async def check(name,spec):
            async with sem:
                report[name]=await self._evaluate(spec)
        tasks={asyncio.create_task(check(name,spec)):name for name,spec in selected.items()}
        expired=set()
        try:
            if tasks:
                _,pending=await asyncio.wait(tasks,timeout=deadline)
                expired={tasks[task] for task in pending}
        finally:
            for task in tasks:
                if not task.done():task.cancel()
            if tasks:await asyncio.gather(*tasks,return_exceptions=True)
        return {name:report.get(name,{"ok":False,"critical":spec[1]}) if name not in expired else {"ok":False,"critical":spec[1]} for name,spec in selected.items()}
    async def ready(self,*,deadline=None):
        return all(r["ok"] for r in (await self.run(deadline=deadline)).values() if r["critical"])
    async def response(self,*,detailed=False,deadline=None):
        if type(detailed) is not bool:raise ValueError("Invalid detail policy")
        report=await self.run(deadline=deadline)
        ok=all(r["ok"] for r in report.values() if r["critical"])
        body={"status":"ok" if ok else "unavailable"}
        if detailed:body["checks"]=report
        return JSONResponse(body,status_code=200 if ok else 503,headers={"Cache-Control":"no-store"})
    def router(self,*,prefix="/health",deadline=None):
        from fastapi import APIRouter
        if not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
        if deadline is not None:deadline=probe_timeout(deadline)
        router=APIRouter(prefix=prefix)
        @router.get("/ready",include_in_schema=False)
        async def ready():return await self.response(deadline=deadline)
        @router.get("/live",include_in_schema=False)
        async def live():return JSONResponse({"status":"ok"},headers={"Cache-Control":"no-store"})
        return router
    def catalog(self):
        return {n:{"critical":c,"timeout":t} for n,(_,c,t) in self._checks.items()}


    def names(self):
        return tuple(self._checks)

    def require_names(self,names):
        from itertools import islice
        if isinstance(names,(str,bytes)):raise ValueError("Invalid probe selection")
        rows=tuple(probe_name(n) for n in islice(names,101))
        if len(rows)>100 or len(set(rows))!=len(rows) or any(n not in self._checks for n in rows):
            raise ValueError("Invalid probe selection")
        return rows

    def register_many(self,specs):
        """Validate a complete configuration before changing the registry."""
        if not isinstance(specs,dict) or not 1<=len(specs)<=100:
            raise ValueError("Invalid probe inventory")
        prepared=AsyncHealthChecks(concurrency=self.concurrency)
        for name,options in specs.items():
            if not isinstance(options,dict) or not {"callback"}<=options.keys() or not options.keys()<={"callback","critical","timeout"}:
                raise ValueError("Invalid probe specification")
            prepared.register(name,**options)
        if prepared._checks.keys()&self._checks.keys() or len(prepared._checks)+len(self._checks)>100:
            raise ValueError("Duplicate or excessive probes")
        self._checks.update(prepared._checks)
        return self

    def remove_many(self,names):
        rows=self.require_names(names)
        for name in rows:del self._checks[name]
        return rows

    def critical_names(self):
        return tuple(n for n,(_,critical,_) in self._checks.items() if critical)

    def optional_names(self):
        return tuple(n for n,(_,critical,_) in self._checks.items() if not critical)

    async def run_authorized(self,names,*,actor,authorize,deadline=None):
        from .orm_tools import sync_call
        rows=self.require_names(names)
        if actor is None or not callable(authorize):raise PermissionError("Health report denied")
        snapshot={name:self._checks[name] for name in rows}
        if any(sync_call(authorize,actor,n) is not True for n in rows):
            raise PermissionError("Health report denied")
        selected=AsyncHealthChecks(concurrency=self.concurrency)
        selected._checks=snapshot
        return await selected.run(deadline=deadline)

    async def ready_subset(self,names,*,deadline=None):
        rows=self.require_names(names)
        if not rows:raise ValueError("Expected at least one probe")
        report=await self.run(rows,deadline=deadline)
        return all(v["ok"] for v in report.values() if v["critical"])

    async def summary(self,names=None,*,deadline=None):
        report=await self.run(names,deadline=deadline)
        return {"ready":all(v["ok"] for v in report.values() if v["critical"]),
                "total":len(report),"passed":sum(v["ok"] for v in report.values()),
                "failed":tuple(n for n,v in report.items() if not v["ok"]),
                "critical_failed":tuple(n for n,v in report.items() if v["critical"] and not v["ok"])}

    def subset(self,names):
        rows=self.require_names(names)
        result=AsyncHealthChecks(concurrency=self.concurrency)
        result._checks={n:self._checks[n] for n in rows}
        return result
