"""Compose server-defined action policies and mandatory deny checks."""
from dataclasses import dataclass
from .authorization_policy_composition import PolicySet
@dataclass(frozen=True)
class ActionPolicy:
    allow: tuple
    deny: tuple=()
    mode: str="all"
class NamedActions:
    def __init__(self,rules):
        if not isinstance(rules,dict) or not 1<=len(rules)<=100:
            raise ValueError("Invalid action registry")
        self.rules={}
        for name,rule in rules.items():
            if not isinstance(name,str) or not 1<=len(name)<=100 or not isinstance(rule,ActionPolicy) or type(rule.allow) is not tuple or type(rule.deny) is not tuple or len(rule.deny)>32 or not all(callable(p) for p in rule.deny):
                raise ValueError("Invalid action policy")
            self.rules[name]=(PolicySet(rule.allow,mode=rule.mode),rule.deny)
    def permits(self,action,user,*args,**kwargs):
        if user is None or not isinstance(action,str) or action not in self.rules: return False
        allow,deny=self.rules[action]
        if any(p(user,*args,**kwargs) is not False for p in deny): return False
        return allow(user,*args,**kwargs)
    def require(self,action,user,*args,**kwargs):
        if not self.permits(action,user,*args,**kwargs):
            raise PermissionError("Action denied")
        return user

    def actions(self):
        return tuple(self.rules)

    def has_action(self,action):
        return isinstance(action,str) and action in self.rules

    def permitted_actions(self,user,*args,**kwargs):
        return tuple(k for k in self.rules if self.permits(k,user,*args,**kwargs))

    def denied_actions(self,user,*args,**kwargs):
        return tuple(k for k in self.rules if not self.permits(k,user,*args,**kwargs))

    def require_all(self,actions,user,*args,**kwargs):
        if not isinstance(actions,(tuple,list)) or not 1<=len(actions)<=100 or len(set(actions))!=len(actions): raise ValueError("Invalid actions")
        for action in actions: self.require(action,user,*args,**kwargs)
        return tuple(actions)

    def decision_report(self,actions,user,*args,**kwargs):
        if not isinstance(actions,(tuple,list)) or len(actions)>100 or any(not isinstance(a,str) for a in actions): raise ValueError("Invalid actions")
        return {a:self.permits(a,user,*args,**kwargs) for a in actions}

    def guard(self,action,handler):
        from .orm_tools import sync_call
        if not self.has_action(action) or not callable(handler): raise ValueError("Invalid guard")
        def invoke(user,*args,**kwargs):
            self.require(action,user,*args,**kwargs)
            return sync_call(handler,user,*args,**kwargs)
        return invoke

    def catalog(self):
        return {k:{"allow":len(p.policies),"deny":len(d),"mode":p.mode} for k,(p,d) in self.rules.items()}

    def select_actions(self,actions):
        if not isinstance(actions,(tuple,list)) or not 1<=len(actions)<=100 or len(set(actions))!=len(actions) or not set(actions)<=self.rules.keys(): raise ValueError("Invalid actions")
        return NamedActions({a:ActionPolicy(self.rules[a][0].policies,self.rules[a][1],self.rules[a][0].mode) for a in actions})

    def with_mandatory_deny(self,action,callback):
        if not self.has_action(action) or not callable(callback): raise ValueError("Invalid deny policy")
        return NamedActions({k:ActionPolicy(p.policies,(*d,callback) if k==action else d,p.mode) for k,(p,d) in self.rules.items()})


    async def permits_async(self, action, user, *args, **kwargs):
        """Evaluate explicit boolean policies without blocking the event loop."""
        if user is None or not self.has_action(action):
            return False
        allow, deny = self.rules[action]
        for policy in deny:
            if await _decision(policy, user, *args, **kwargs) is not False:
                return False
        for policy in allow.policies:
            granted = await _decision(policy, user, *args, **kwargs) is True
            if allow.mode == "all" and not granted:
                return False
            if allow.mode == "any" and granted:
                return True
        return allow.mode == "all"

    async def require_async(self, action, user, *args, **kwargs):
        if not await self.permits_async(action, user, *args, **kwargs):
            raise PermissionError("Action denied")
        return user

    async def permitted_actions_async(self, user, *args, **kwargs):
        return tuple(action for action, decision in (await self.decision_report_async(
            self.actions(), user, *args, **kwargs)).items() if decision)

    async def denied_actions_async(self, user, *args, **kwargs):
        return tuple(action for action, decision in (await self.decision_report_async(
            self.actions(), user, *args, **kwargs)).items() if not decision)

    async def require_all_async(self, actions, user, *args, **kwargs):
        names = _action_names(actions, require_nonempty=True)
        if any(not self.has_action(action) for action in names):
            raise PermissionError("Action denied")
        for action in names:
            await self.require_async(action, user, *args, **kwargs)
        return names

    async def require_any_async(self, actions, user, *args, **kwargs):
        names = _action_names(actions, require_nonempty=True)
        if any(not self.has_action(action) for action in names):
            raise PermissionError("Action denied")
        for action in names:
            if await self.permits_async(action, user, *args, **kwargs):
                return action
        raise PermissionError("Action denied")

    async def decision_report_async(self, actions, user, *args, **kwargs):
        names = _action_names(actions)
        return {action: await self.permits_async(action, user, *args, **kwargs)
                for action in names}

    def guard_async(self, action, handler):
        if not self.has_action(action) or not callable(handler):
            raise ValueError("Invalid guard")
        async def invoke(user, *args, **kwargs):
            await self.require_async(action, user, *args, **kwargs)
            return await _decision(handler, user, *args, **kwargs)
        return invoke

    def dependency_async(self, action, current_user):
        from fastapi import Depends, HTTPException
        if not self.has_action(action) or not callable(current_user):
            raise ValueError("Invalid dependency")
        async def dependency(user=Depends(current_user)):
            if not await self.permits_async(action, user):
                raise HTTPException(403, "Forbidden", headers={"Cache-Control": "no-store"})
            return user
        return dependency


def _action_names(actions, *, require_nonempty=False):
    if not isinstance(actions, (list, tuple)) or len(actions) > 100:
        raise ValueError("Invalid actions")
    if require_nonempty and not actions:
        raise ValueError("Invalid actions")
    if any(not isinstance(a, str) or not 1 <= len(a) <= 100 for a in actions):
        raise ValueError("Invalid actions")
    if len(set(actions)) != len(actions):
        raise ValueError("Duplicate actions")
    return tuple(actions)


async def _decision(callback, *args, **kwargs):
    from inspect import isawaitable, iscoroutinefunction
    from starlette.concurrency import run_in_threadpool
    if iscoroutinefunction(callback):
        return await callback(*args, **kwargs)
    result = await run_in_threadpool(callback, *args, **kwargs)
    return await result if isawaitable(result) else result
