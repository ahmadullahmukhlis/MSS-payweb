class PolicySet:
    def __init__(self,policies,*,mode="all"):
        self.policies=tuple(policies)
        if not self.policies or len(self.policies)>32 or not all(callable(p) for p in self.policies) or mode not in ("all","any"):
            raise ValueError("Invalid policy composition")
        self.mode=mode
    def __call__(self,user,*args,**kwargs):
        if user is None:return False
        decisions=(policy(user,*args,**kwargs) is True for policy in self.policies)
        return all(decisions) if self.mode=="all" else any(decisions)

def owner_policy(resolve_owner,resolve_identity):
    def authorize(user,resource):
        identity=resolve_identity(user)
        return identity is not None and resolve_owner(resource)==identity
    return authorize

def deny_policy(user,*args,**kwargs):
    return False

def authenticated_policy(user,*args,**kwargs):
    return user is not None

def policy_not(policy):
    if not callable(policy): raise TypeError("Expected policy")
    from .orm_tools import sync_call
    def check(user,*args,**kwargs):
        if user is None: return False
        return sync_call(policy,user,*args,**kwargs) is False
    return check

def policy_all(*policies):
    return PolicySet(policies,mode="all")

def policy_any(*policies):
    return PolicySet(policies,mode="any")

def policy_decisions(policies,user,*args,**kwargs):
    from collections.abc import Mapping
    from .orm_tools import sync_call
    if not isinstance(policies,Mapping) or not 1<=len(policies)<=32 or any(not isinstance(k,str) or not k or not callable(v) for k,v in policies.items()): raise ValueError("Invalid policy inventory")
    return {k:user is not None and sync_call(v,user,*args,**kwargs) is True for k,v in policies.items()}

def policy_require(policy,user,*args,**kwargs):
    from .orm_tools import sync_call
    if not callable(policy): raise TypeError("Expected policy")
    if user is None or sync_call(policy,user,*args,**kwargs) is not True: raise PermissionError("Not authorized")
    return user

def policy_when(condition,policy,otherwise=deny_policy):
    from .orm_tools import sync_call
    if not all(callable(v) for v in (condition,policy,otherwise)): raise TypeError("Expected callbacks")
    def check(user,*args,**kwargs):
        if user is None: return False
        result=sync_call(condition,user,*args,**kwargs)
        if type(result) is not bool: return False
        return sync_call(policy if result else otherwise,user,*args,**kwargs) is True
    return check

def attribute_policy(resolve,expected):
    from .orm_tools import sync_call
    if not callable(resolve): raise TypeError("Expected resolver")
    def check(user,*args,**kwargs):
        if user is None: return False
        value=sync_call(resolve,user)
        return type(value) is type(expected) and value==expected
    return check

def policy_guard(policy,handler):
    from .orm_tools import sync_call
    if not callable(policy) or not callable(handler): raise TypeError("Expected callbacks")
    def invoke(user,*args,**kwargs):
        policy_require(policy,user,*args,**kwargs)
        return sync_call(handler,user,*args,**kwargs)
    return invoke
