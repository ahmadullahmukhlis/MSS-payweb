"""Detailed atomic admission for shared async token-bucket policies."""
from fastapi import HTTPException,Request,Response
from .async_named_rate_limits import AsyncNamedRateLimits,invoke,PRIVATE
from .distributed_rate_limit_route_contract import scoped_key
from .rate_limit_async_token_bucket import AsyncTokenBucket

class ReportedRateLimits(AsyncNamedRateLimits):
    """Reports contain policy names, not identities or hashed backend keys.

    All selected policies must use the same AsyncTokenBucket instance. This
    backend is process-local; distributed enforcement needs another backend.
    """
    def _plan(self,identities,costs):
        if not isinstance(identities,dict):raise ValueError("Invalid identities")
        names=self.require_names(list(identities))
        rows=self._snapshot(names)
        backend=self._atomic_backend(rows)
        if not isinstance(backend,AsyncTokenBucket):raise ValueError("Expected token bucket")
        costs=self._costs(names,costs)
        keys={name:scoped_key(name,identities[name]) for name in names}
        if any(cost>backend.capacity for cost in costs.values()):raise ValueError("Cost exceeds capacity")
        return backend,keys,{keys[n]:costs[n] for n in names}

    async def _report(self,backend,keys,costs):
        try:r=await backend.acquire_report(costs)
        except Exception:raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
        return {"allowed":r["allowed"],"reason":r["reason"],
                "blocked":tuple(n for n,k in keys.items() if k in r["blocked"]),
                "remaining":{n:r["remaining"][k] for n,k in keys.items()},
                "retry_after":r["retry_after"]}

    async def admission_report(self,identities,*,costs=None):
        return await self._report(*self._plan(identities,costs))

    async def inspect_report(self,identities,*,costs=None):
        """Token availability only; does not predict new-key capacity admission."""
        backend,keys,costs=self._plan(identities,costs)
        try:rows=await backend.inspect_many(costs)
        except Exception:raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
        return {n:{"allowed":rows[k].allowed,"remaining":rows[k].remaining,
                   "retry_after":rows[k].retry_after} for n,k in keys.items()}

    def _require_report(self,report):
        if report["allowed"]:return report
        if report["reason"]=="capacity":
            raise HTTPException(503,"Rate limiter capacity exhausted",headers={**PRIVATE,"Retry-After":str(self.retry_after)})
        raise HTTPException(429,"Rate limit exceeded",headers={**PRIVATE,"Retry-After":str(max(1,report["retry_after"]))})

    async def require_report(self,identities,*,costs=None):
        try:report=await self.admission_report(identities,costs=costs)
        except (ValueError,UnicodeError):raise HTTPException(400,"Invalid rate limit selection",headers=PRIVATE) from None
        except KeyError:raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
        return self._require_report(report)

    def reported_dependencies(self,names,*,costs=None,expose_remaining=False):
        if type(expose_remaining) is not bool:raise ValueError("Invalid header policy")
        names=self.require_names(names);costs=self._costs(names,costs)
        backend=self._atomic_backend(self._snapshot(names))
        if not isinstance(backend,AsyncTokenBucket) or any(v>backend.capacity for v in costs.values()):
            raise ValueError("Invalid token bucket configuration")
        async def check(request:Request,response:Response):
            rows=self._snapshot(names)
            try:
                backend=self._atomic_backend(rows)
                if not isinstance(backend,AsyncTokenBucket) or any(v>backend.capacity for v in costs.values()):raise ValueError()
            except ValueError:raise HTTPException(503,"Rate limiter unavailable",headers=PRIVATE) from None
            keys={n:scoped_key(n,await self._identity(n,resolver,request)) for n,_,resolver in rows}
            report=self._require_report(await self._report(backend,keys,{keys[n]:costs[n] for n in names}))
            if expose_remaining:
                # Informational minimum across selected policies, not a reservation.
                response.headers["X-RateLimit-Remaining"]=str(int(min(report["remaining"].values())))
                response.headers["Cache-Control"]="no-store"
            return report
        return check

    def reported_dependency(self,name,*,cost=1,expose_remaining=False):
        return self.reported_dependencies([name],costs={name:cost},expose_remaining=expose_remaining)

    async def _authorized_plan(self,identities,actor,authorize):
        if actor is None or not callable(authorize):raise PermissionError("Rate limit administration denied")
        backend,keys,costs=self._plan(identities,None)
        for name in keys:
            if await invoke(authorize,actor,name,identities[name]) is not True:
                raise PermissionError("Rate limit administration denied")
        return backend,keys,costs

    async def reset_selected(self,identities,*,actor,authorize,confirmed=False):
        if confirmed is not True:raise PermissionError("Reset confirmation required")
        if not isinstance(identities,dict):raise ValueError("Invalid identities")
        snapshot=dict(identities)
        backend,keys,_=await self._authorized_plan(snapshot,actor,authorize)
        removed=await backend.reset_many(tuple(keys.values()))
        return tuple(n for n,k in keys.items() if k in removed)

    def clone(self):
        result=ReportedRateLimits(retry_after=self.retry_after)
        result._policies=dict(self._policies)
        return result
