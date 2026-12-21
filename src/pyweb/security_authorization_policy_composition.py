def _compose(policies,*,match_all,fail_closed):
    if not 1<=len(policies)<=100 or not all(callable(p) for p in policies) or type(fail_closed) is not bool:raise ValueError("Expected policies")
    def check(*args,**kwargs):
        for policy in policies:
            try:allowed=policy(*args,**kwargs) is True
            except Exception:
                if fail_closed:return False
                raise
            if match_all and not allowed:return False
            if not match_all and allowed:return True
        return match_all
    return check

def all_policies(*policies,fail_closed=False):
    return _compose(policies,match_all=True,fail_closed=fail_closed)

def any_policy(*policies,fail_closed=False):
    return _compose(policies,match_all=False,fail_closed=fail_closed)

def deny_unless(policy):
    if not callable(policy): raise TypeError('Expected policy')
    def check(*args,**kwargs):
        if policy(*args,**kwargs) is not True: raise PermissionError('Policy denied')
        return True
    return check

def not_policy(policy):
    if not callable(policy): raise TypeError('Expected policy')
    def check(*args,**kwargs):
        result=policy(*args,**kwargs)
        return result is False
    return check

def named_policies(policies):
    if not isinstance(policies,dict) or not 1<=len(policies)<=100 or any(not isinstance(k,str) or not k or not callable(v) for k,v in policies.items()): raise ValueError('Invalid named policies')
    return dict(policies)

def evaluate_policies(policies,*args,**kwargs):
    from .orm_tools import sync_call
    result={}
    for name,policy in named_policies(policies).items():
        try: allowed=sync_call(policy,*args,**kwargs) is True
        except Exception: allowed=False
        result[name]=allowed
    return result

def require_named(policies,names):
    p=named_policies(policies)
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or len(set(names))!=len(names) or not set(names)<=p.keys(): raise ValueError('Invalid policies')
    return all_policies(*(p[n] for n in names),fail_closed=True)

def require_any_named(policies,names):
    p=named_policies(policies)
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or len(set(names))!=len(names) or not set(names)<=p.keys(): raise ValueError('Invalid policies')
    return any_policy(*(p[n] for n in names),fail_closed=True)

def policy_decision(policies,*args,**kwargs):
    result=evaluate_policies(policies,*args,**kwargs)
    return {'allowed':all(result.values()),'denied':tuple(k for k,v in result.items() if not v)}

def conditional_policy(condition,policy):
    if not callable(condition) or not callable(policy): raise TypeError('Expected policies')
    def check(*args,**kwargs):
        from .orm_tools import sync_call
        return sync_call(condition,*args,**kwargs) is True and sync_call(policy,*args,**kwargs) is True
    return check

def observed_policy(policy,observer):
    if not callable(policy) or not callable(observer): raise TypeError('Expected callbacks')
    def check(*args,**kwargs):
        from .orm_tools import sync_call
        allowed=sync_call(policy,*args,**kwargs) is True
        sync_call(observer,allowed)
        return allowed
    return check

def policy_dependency(policy):
    from fastapi import Request,HTTPException
    if not callable(policy): raise TypeError('Expected policy')
    def check(request:Request):
        from .orm_tools import sync_call
        if sync_call(policy,request) is not True: raise HTTPException(403,'Forbidden',headers={'Cache-Control':'no-store'})
        return True
    return check
