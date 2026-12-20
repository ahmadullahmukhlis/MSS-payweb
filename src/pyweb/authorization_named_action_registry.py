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
