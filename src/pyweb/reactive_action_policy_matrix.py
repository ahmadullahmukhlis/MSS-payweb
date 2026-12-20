from .reactive import NAME
from itertools import islice
def _roles(values):
    if isinstance(values,str): raise ValueError("Expected role inventory")
    rows=tuple(islice(values,129))
    if len(rows)>128 or any(not isinstance(r,str) or not 1<=len(r)<=128 or any(ord(c)<33 or ord(c)>126 for c in r) for r in rows): raise ValueError("Invalid roles")
    return frozenset(rows)
class ActionPolicy:
    def __init__(self,permissions,role_loader):
        if not callable(role_loader): raise TypeError("Role loader required")
        if not isinstance(permissions,dict) or len(permissions)>1000: raise ValueError("Invalid permissions")
        self.permissions={}
        for pair,roles in permissions.items():
            if not isinstance(pair,tuple) or len(pair)!=2 or any(not isinstance(n,str) or not NAME.fullmatch(n) for n in pair): raise ValueError("Invalid component or action")
            self.permissions[pair]=_roles(roles)
        self.role_loader=role_loader
    def __call__(self,user,component,action):
        if user is None or not isinstance(component,str) or not isinstance(action,str): return False
        allowed=self.permissions.get((component,action),frozenset())
        if not allowed: return False
        try: return bool(allowed.intersection(_roles(self.role_loader(user))))
        except (TypeError,ValueError): return False
