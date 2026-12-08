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
