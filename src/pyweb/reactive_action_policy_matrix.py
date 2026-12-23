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

def action_policy_pairs(policy):
    if not isinstance(policy,ActionPolicy):raise TypeError('Expected action policy')
    return tuple(sorted(policy.permissions))

def action_policy_roles(policy,component,action):
    action_policy_pairs(policy)
    return tuple(sorted(policy.permissions.get((component,action),())))

def action_policy_components(policy):
    return tuple(sorted({component for component,_ in action_policy_pairs(policy)}))

def action_policy_actions(policy,component):
    return tuple(action for c,action in action_policy_pairs(policy) if c==component)

def action_policy_select(policy,pairs):
    from itertools import islice
    available=set(action_policy_pairs(policy));rows=tuple(islice(pairs,1001))
    if len(rows)>1000 or any(not isinstance(v,tuple) or v not in available for v in rows) or len(set(rows))!=len(rows):raise ValueError('Invalid action selection')
    return ActionPolicy({k:policy.permissions[k] for k in rows},policy.role_loader)

def action_policy_restrict(policy,roles):
    allowed=_roles(roles)
    return ActionPolicy({k:policy.permissions[k]&allowed for k in action_policy_pairs(policy)},policy.role_loader)

def action_policy_intersection(left,right):
    if not isinstance(left,ActionPolicy) or not isinstance(right,ActionPolicy) or left.role_loader is not right.role_loader:raise ValueError('Incompatible policies')
    return ActionPolicy({k:left.permissions[k]&right.permissions[k] for k in left.permissions.keys()&right.permissions.keys()},left.role_loader)

def action_policy_decisions(policy,user,pairs):
    selected=action_policy_select(policy,pairs)
    return {k:selected(user,*k) for k in selected.permissions}

def action_policy_require_all(policy,user,pairs):
    decisions=action_policy_decisions(policy,user,pairs)
    if not decisions or not all(decisions.values()):raise PermissionError('Action denied')
    return tuple(decisions)

def action_policy_diff(before,after):
    a,b=set(action_policy_pairs(before)),set(action_policy_pairs(after))
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'changed':tuple(sorted(k for k in a&b if before.permissions[k]!=after.permissions[k]))}
