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
    async def run_one(self,name):
        callback,critical,timeout=self._checks[probe_name(name)]
        try:
            async with asyncio.timeout(timeout):
                result=callback()
                if not inspect.isawaitable(result):raise TypeError("Expected async probe")
                ok=await result is True
        except Exception:ok=False
        return {"ok":ok,"critical":critical}
    async def run(self,names=None):
        names=tuple(self._checks) if names is None else tuple(names)
        if len(names)>100 or len(set(names))!=len(names) or any(n not in self._checks for n in names):raise ValueError("Invalid probe selection")
        sem=asyncio.Semaphore(self.concurrency)
        async def check(name):
            async with sem:return name,await self.run_one(name)
        return dict(await asyncio.gather(*(check(n) for n in names)))
    async def ready(self):
        return all(r["ok"] for r in (await self.run()).values() if r["critical"])
    async def response(self,*,detailed=False):
        if type(detailed) is not bool:raise ValueError("Invalid detail policy")
        report=await self.run()
        ok=all(r["ok"] for r in report.values() if r["critical"])
        body={"status":"ok" if ok else "unavailable"}
        if detailed:body["checks"]=report
        return JSONResponse(body,status_code=200 if ok else 503,headers={"Cache-Control":"no-store"})
    def router(self,*,prefix="/health"):
        from fastapi import APIRouter
        if not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)+",prefix):raise ValueError("Invalid prefix")
        router=APIRouter(prefix=prefix)
        @router.get("/ready",include_in_schema=False)
        async def ready():return await self.response()
        @router.get("/live",include_in_schema=False)
        async def live():return JSONResponse({"status":"ok"},headers={"Cache-Control":"no-store"})
        return router
    def catalog(self):
        return {n:{"critical":c,"timeout":t} for n,(_,c,t) in self._checks.items()}
