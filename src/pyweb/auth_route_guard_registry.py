"""Build explicit route authentication dependencies from registered guards."""
from .auth_guards import AuthManager
class GuardProfiles:
    def __init__(self,manager,profiles):
        if not isinstance(manager,AuthManager) or not isinstance(profiles,dict) or not 1<=len(profiles)<=100:
            raise ValueError("Invalid guard profiles")
        self.manager=manager
        self.profiles={}
        for name,guards in profiles.items():
            if not isinstance(name,str) or not name or not isinstance(guards,(tuple,list)) or not 1<=len(guards)<=10 or any(not isinstance(g,str) or g not in manager.guards for g in guards) or len(set(guards))!=len(guards):
                raise ValueError("Invalid guard profile")
            self.profiles[name]=tuple(guards)
    def dependency(self,profile,*,mode="required"):
        if profile not in self.profiles or mode not in ("required","optional","guest"):
            raise ValueError("Unknown guard profile or mode")
        factory={"required":self.manager.require,"optional":self.manager.optional,"guest":self.manager.guest}[mode]
        return factory(*self.profiles[profile])

    def names(self):
        return tuple(self.profiles)

    def has(self,name):
        return isinstance(name,str) and name in self.profiles

    def guards(self,name):
        return tuple(self.profiles[name])

    def catalog(self):
        return dict(self.profiles)

    def with_profile(self,name,guards):
        return GuardProfiles(self.manager,{**self.profiles,name:guards})

    def without_profile(self,name):
        if name not in self.profiles: raise KeyError(name)
        return GuardProfiles(self.manager,{k:v for k,v in self.profiles.items() if k!=name})

    def merge(self,other):
        if not isinstance(other,GuardProfiles) or other.manager is not self.manager or set(other.profiles)&self.profiles.keys(): raise ValueError('Incompatible profiles')
        return GuardProfiles(self.manager,{**self.profiles,**other.profiles})

    def profiles_for(self,guard):
        if guard not in self.manager.guards: raise KeyError(guard)
        return tuple(name for name,guards in self.profiles.items() if guard in guards)

    def dependency_many(self,names,*,mode='required'):
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100 or any(not self.has(n) for n in names) or len(set(names))!=len(names): raise ValueError('Invalid profile selection')
        return {name:self.dependency(name,mode=mode) for name in names}

    def combined(self,name,*profiles):
        if not profiles or any(not self.has(n) for n in profiles): raise ValueError('Unknown profile')
        guards=tuple(dict.fromkeys(g for n in profiles for g in self.profiles[n]))
        return self.with_profile(name,guards)

    def principal(self,profile,*,optional=False):
        if type(optional) is not bool: raise ValueError("Invalid optional policy")
        guards=self.guards(profile)
        return self.manager.optional_principal(*guards) if optional else self.manager.require_principal(*guards)

    def identity_dependency(self,profile):
        return self.manager.require_id(*self.guards(profile))

    def attribute_dependency(self,profile,attribute,expected):
        return self.manager.require_attribute(attribute,expected,*self.guards(profile))

    def select(self,names):
        if not isinstance(names,(list,tuple)) or not 1<=len(names)<=100 or len(set(names))!=len(names) or any(not self.has(k) for k in names): raise ValueError("Invalid profiles")
        return GuardProfiles(self.manager,{k:self.profiles[k] for k in names})

    def require_profiles(self,names):
        return self.select(names).names()

    def guard_order(self,profile):
        return {name:i for i,name in enumerate(self.guards(profile))}

    def profile_changes(self,other):
        if not isinstance(other,GuardProfiles) or other.manager is not self.manager: raise ValueError("Incompatible profiles")
        a,b=self.profiles,other.profiles
        return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

    def require_guard(self,profile,guard):
        if guard not in self.guards(profile): raise ValueError("Required guard absent")
        return self

    def restrict(self,profile,guards):
        if not isinstance(guards,(list,tuple)) or not guards or not set(guards)<=set(self.guards(profile)): raise ValueError("Invalid restriction")
        original=self.guards(profile)
        return self.with_profile(profile,[g for g in original if g in guards])

    def route_dependencies(self,routes):
        from fastapi import Depends
        if not isinstance(routes,dict) or not 1<=len(routes)<=100: raise ValueError("Invalid route inventory")
        result={}
        for name,policy in routes.items():
            if not isinstance(name,str) or not name or not isinstance(policy,dict) or set(policy)!={"profile","mode"}: raise ValueError("Invalid route policy")
            result[name]=Depends(self.dependency(policy["profile"],mode=policy["mode"]))
        return result

def route_guard_policy(profiles,routes):
    if not isinstance(profiles,GuardProfiles) or not isinstance(routes,dict) or not 1<=len(routes)<=100:raise ValueError("Invalid policies")
    result={}
    for name,row in routes.items():
        if not isinstance(name,str) or not name or not isinstance(row,dict) or set(row)!={"profile","mode"} or not profiles.has(row["profile"]) or row["mode"] not in ("required","optional","guest"):raise ValueError("Invalid route policy")
        result[name]=dict(row)
    return result

def route_guard_inventory(profiles,routes):
    return {k:{"guards":profiles.guards(v["profile"]),"mode":v["mode"]} for k,v in route_guard_policy(profiles,routes).items()}

def route_guard_require_modes(profiles,routes,required):
    rows=route_guard_policy(profiles,routes)
    if not isinstance(required,dict) or any(k not in rows or rows[k]["mode"]!=v for k,v in required.items()):raise ValueError("Route mode mismatch")
    return rows

def route_guard_require_guards(profiles,routes,required):
    rows=route_guard_inventory(profiles,routes)
    if not isinstance(required,dict) or any(k not in rows or not set(v)<=set(rows[k]["guards"]) for k,v in required.items()):raise ValueError("Route guard mismatch")
    return rows

def route_guard_policy_changes(profiles,previous,current):
    a,b=(route_guard_inventory(profiles,v) for v in (previous,current))
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def route_guard_regressions(profiles,previous,current):
    a,b=(route_guard_inventory(profiles,v) for v in (previous,current))
    return tuple(k for k,v in a.items() if v["mode"]=="required" and (k not in b or b[k]["mode"]!="required" or b[k]["guards"]!=v["guards"]))

def route_guard_release_require(profiles,previous,current):
    if route_guard_regressions(profiles,previous,current):raise RuntimeError("Route guard regression")
    return route_guard_policy(profiles,current)

def route_guard_dependency_map(profiles,routes):
    return profiles.route_dependencies(route_guard_policy(profiles,routes))

def route_guard_summary(profiles,routes):
    from collections import Counter
    return dict(Counter(v["mode"] for v in route_guard_policy(profiles,routes).values()))

def route_guard_policy_digest(profiles,routes):
    import hashlib,json
    return hashlib.sha256(json.dumps(route_guard_inventory(profiles,routes),sort_keys=True,separators=(",",":")).encode()).hexdigest()
