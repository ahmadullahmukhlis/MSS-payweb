def all_policies(*policies):
    if not policies or not all(callable(p) for p in policies):raise ValueError("Expected policies")
    def check(*args,**kwargs):
        return all(policy(*args,**kwargs) is True for policy in policies)
    return check

def any_policy(*policies):
    if not policies or not all(callable(p) for p in policies):raise ValueError("Expected policies")
    def check(*args,**kwargs):
        return any(policy(*args,**kwargs) is True for policy in policies)
    return check
