"""Composable async authorization policies. Callbacks must be nonblocking.

Decisions must be literal booleans. Errors fail closed by default; task
cancellation always propagates. These helpers do not provide object scoping.
"""
import asyncio
import inspect
import math
from .security_authorization_policy_composition import named_policies


async def _decision(policy,*args,**kwargs):
    result=policy(*args,**kwargs)
    if inspect.isawaitable(result):result=await result
    if type(result) is not bool:raise TypeError("Expected boolean policy decision")
    return result


def _policies(policies,fail_closed=True):
    if not 1<=len(policies)<=100 or any(not callable(p) for p in policies) or type(fail_closed) is not bool:
        raise ValueError("Invalid policies")
    return tuple(policies)


def async_all_policies(*policies,fail_closed=True):
    rows=_policies(policies,fail_closed)
    async def check(*args,**kwargs):
        try:
            for policy in rows:
                if not await _decision(policy,*args,**kwargs):return False
            return True
        except Exception:
            if fail_closed:return False
            raise
    return check


def async_any_policy(*policies,fail_closed=True):
    rows=_policies(policies,fail_closed)
    async def check(*args,**kwargs):
        try:
            for policy in rows:
                if await _decision(policy,*args,**kwargs):return True
            return False
        except Exception:
            if fail_closed:return False
            raise
    return check


def async_threshold_policy(minimum,*policies):
    rows=_policies(policies)
    if type(minimum) is not int or not 1<=minimum<=len(rows):raise ValueError("Invalid threshold")
    async def check(*args,**kwargs):
        votes=0
        try:
            for index,policy in enumerate(rows):
                votes+=await _decision(policy,*args,**kwargs)
                if votes>=minimum:return True
                if votes+len(rows)-index-1<minimum:return False
        except Exception:return False
        return False
    return check


def async_denial_overrides(grant,*denials):
    rows=_policies(denials)
    if not callable(grant):raise TypeError("Expected grant policy")
    async def check(*args,**kwargs):
        try:
            for denial in rows:
                if await _decision(denial,*args,**kwargs):return False
            return await _decision(grant,*args,**kwargs)
        except Exception:return False
    return check


async def async_evaluate_policies(policies,*args,**kwargs):
    rows=named_policies(policies)
    result={}
    for name,policy in rows.items():
        try:result[name]=await _decision(policy,*args,**kwargs)
        except Exception:result[name]=False
    return result


async def async_require_policy(policy,*args,**kwargs):
    if not await async_all_policies(policy)(*args,**kwargs):raise PermissionError("Policy denied")
    return True


def async_conditional_policy(condition,policy):
    return async_all_policies(condition,policy)


def async_policy_map(policies,selector):
    rows=named_policies(policies)
    if not callable(selector):raise TypeError("Expected selector")
    async def check(*args,**kwargs):
        try:
            name=selector(*args,**kwargs)
            if inspect.isawaitable(name):name=await name
            return isinstance(name,str) and name in rows and await _decision(rows[name],*args,**kwargs)
        except Exception:return False
    return check


def async_policy_timeout(policy,*,seconds=5):
    if not callable(policy):raise TypeError("Expected policy")
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=120:
        raise ValueError("Invalid policy deadline")
    async def check(*args,**kwargs):
        timer=asyncio.timeout(seconds)
        try:
            async with timer:allowed=await _decision(policy,*args,**kwargs)
            return allowed and not timer.expired()
        except Exception:return False
    return check


def async_policy_dependency(policy):
    from fastapi import Request,HTTPException
    check=async_all_policies(policy)
    async def dependency(request:Request):
        if not await check(request):
            raise HTTPException(403,"Forbidden",headers={"Cache-Control":"no-store"})
        return True
    return dependency
