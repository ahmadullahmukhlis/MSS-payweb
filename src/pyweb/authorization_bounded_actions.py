"""Bounded, fail-closed named authorization reports and protected guards."""
import asyncio
from math import isfinite
from types import MappingProxyType
from .authorization_named_action_registry import NamedActions,ActionPolicy,_action_names,_decision

class AuthorizationUnavailable(RuntimeError):
    """A policy could not produce an authoritative decision."""

class BoundedActions:
    """Immutable callback inventory and cooperative per-evaluation deadline.

    Decisions are not cached across requests. Callbacks must be trusted and
    non-mutating; synchronous threadpool callbacks cannot be forcibly stopped.
    A failed/invalid policy never grants access, even in an any-policy rule.
    """
    def __init__(self,rules,*,seconds=5):
        if type(seconds) not in (int,float) or not isfinite(seconds) or not 0<seconds<=300:raise ValueError("Invalid authorization deadline")
        validated=NamedActions(rules)
        self._rules=MappingProxyType({n:ActionPolicy(tuple(p.policies),tuple(d),p.mode) for n,(p,d) in validated.rules.items()})
        self.seconds=seconds

    def catalog(self):
        return {n:{"allow":len(p.allow),"deny":len(p.deny),"mode":p.mode} for n,p in self._rules.items()}

    def subset(self,actions):
        names=_action_names(actions,require_nonempty=True)
        if any(n not in self._rules for n in names):raise ValueError("Unknown action")
        return BoundedActions({n:self._rules[n] for n in names},seconds=self.seconds)

    async def _evaluate(self,rule,user,args,kwargs,timer):
        async def check(fn):
            value=await _decision(fn,user,*args,**kwargs)
            if timer.expired():raise TimeoutError("Authorization expired")
            if type(value) is not bool:raise AuthorizationUnavailable("Invalid policy response")
            return value
        for policy in rule.deny:
            if await check(policy):return "denied"
        # Evaluate all allow policies so a provider error cannot be hidden
        # behind a successful earlier alternative.
        decisions=[await check(fn) for fn in rule.allow]
        return "allowed" if (all(decisions) if rule.mode=="all" else any(decisions)) else "denied"

    async def report(self,actions,user,*args,**kwargs):
        names=_action_names(actions,require_nonempty=True)
        if user is None:return {n:"denied" for n in names}
        outcomes={}
        timer=asyncio.timeout(self.seconds)
        try:
            async with timer:
                for name in names:
                    if name not in self._rules:outcomes[name]="denied";continue
                    try:outcomes[name]=await self._evaluate(self._rules[name],user,args,kwargs,timer)
                    except TimeoutError:raise
                    except Exception:outcomes[name]="unavailable"
                if timer.expired():raise TimeoutError("Authorization expired")
        except TimeoutError:
            # No partial grants after an expired batch.
            return {n:"unavailable" for n in names}
        return outcomes

    async def permits(self,action,user,*args,**kwargs):
        return (await self.report([action],user,*args,**kwargs))[action]=="allowed"

    async def require(self,action,user,*args,**kwargs):
        decision=(await self.report([action],user,*args,**kwargs))[action]
        if decision=="unavailable":raise AuthorizationUnavailable("Authorization unavailable")
        if decision!="allowed":raise PermissionError("Action denied")
        return user

    async def require_all(self,actions,user,*args,**kwargs):
        rows=await self.report(actions,user,*args,**kwargs)
        if "unavailable" in rows.values():raise AuthorizationUnavailable("Authorization unavailable")
        if any(v!="allowed" for v in rows.values()):raise PermissionError("Action denied")
        return tuple(rows)

    async def require_any(self,actions,user,*args,**kwargs):
        rows=await self.report(actions,user,*args,**kwargs)
        if "unavailable" in rows.values():raise AuthorizationUnavailable("Authorization unavailable")
        for name,decision in rows.items():
            if decision=="allowed":return name
        raise PermissionError("Action denied")

    async def permitted(self,user,*args,**kwargs):
        rows=await self.report(tuple(self._rules),user,*args,**kwargs)
        return tuple(n for n,v in rows.items() if v=="allowed")

    def guard(self,actions,handler):
        names=tuple(self.subset(actions)._rules)
        if not callable(handler):raise TypeError("Expected handler")
        async def invoke(user,*args,**kwargs):
            await self.require_all(names,user,*args,**kwargs)
            return await _decision(handler,user,*args,**kwargs)
        return invoke

    def dependency(self,actions,current_user):
        from fastapi import Depends,HTTPException
        names=tuple(self.subset(actions)._rules)
        if not callable(current_user):raise TypeError("Expected current user")
        async def check(user=Depends(current_user)):
            headers={"Cache-Control":"private, no-store"}
            try:await self.require_all(names,user)
            except AuthorizationUnavailable:raise HTTPException(503,"Authorization unavailable",headers=headers) from None
            except PermissionError:raise HTTPException(403,"Forbidden",headers=headers) from None
            return user
        return check
