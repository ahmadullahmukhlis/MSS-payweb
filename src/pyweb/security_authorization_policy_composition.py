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
