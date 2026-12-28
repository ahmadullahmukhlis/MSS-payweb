"""Build explicit route authentication dependencies from registered guards."""
from .auth_guards import AuthManager
from types import MappingProxyType
import re

def _profile_name(value):
    return isinstance(value,str) and 1<=len(value)<=128 and bool(value.strip()) and value.isprintable()

def _selection(names,available,maximum=100):
    if not isinstance(names,(list,tuple)) or not 1<=len(names)<=maximum or any(not isinstance(n,str) or n not in available for n in names) or len(set(names))!=len(names):
        raise ValueError("Invalid selection")
    return tuple(names)
class GuardProfiles:
    def __init__(self,manager,profiles):
        if not isinstance(manager,AuthManager) or not isinstance(profiles,dict) or not 1<=len(profiles)<=100:
            raise ValueError("Invalid guard profiles")
        self.manager=manager
        self.profiles={}
        for name,guards in profiles.items():
            if not _profile_name(name) or not isinstance(guards,(tuple,list)) or not 1<=len(guards)<=10 or any(not isinstance(g,str) or g not in manager.guards for g in guards) or len(set(guards))!=len(guards):
                raise ValueError("Invalid guard profile")
            self.profiles[name]=tuple(guards)
        self.profiles=MappingProxyType(self.profiles)
    def dependency(self,profile,*,mode="required"):
        if not self.has(profile) or mode not in ("required","optional","guest"):
            raise ValueError("Unknown guard profile or mode")
        guards=self.manager.require_names(*self.profiles[profile])
        factory={"required":self.manager.require,"optional":self.manager.optional,"guest":self.manager.guest}[mode]
        dependency=factory(*guards)
        dependency.__pyweb_guard_contract__=(self.manager,mode,guards)
        return dependency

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
        names=_selection(names,self.profiles)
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
        original=self.guards(profile)
        guards=_selection(guards,original,10)
        return self.with_profile(profile,[g for g in original if g in guards])

    def route_dependencies(self,routes):
        from fastapi import Depends
        if not isinstance(routes,dict) or not 1<=len(routes)<=100: raise ValueError("Invalid route inventory")
        result={}
        for name,policy in routes.items():
            if not isinstance(name,str) or not name or not isinstance(policy,dict) or set(policy)!={"profile","mode"}: raise ValueError("Invalid route policy")
            result[name]=Depends(self.dependency(policy["profile"],mode=policy["mode"]))
        return result

def guard_route_key(method,path):
    import re
    if not isinstance(method,str) or method.upper() not in ("GET","HEAD","POST","PUT","PATCH","DELETE","OPTIONS") or not isinstance(path,str) or not path.startswith("/") or len(path)>512 or any(ord(c)<32 for c in path):raise ValueError("Invalid route")
    return method.upper()+" "+path

def guard_route_catalog(app):
    result={}
    # FastAPI live router branches expose effective dependency contexts, including
    # dependencies inherited at include time. Older releases use flat APIRoutes.
    def effective_routes():
        for route in app.routes:
            if getattr(route,"original_router",None) is not None:
                resolve=getattr(route,"effective_route_contexts",None)
                if not callable(resolve):raise RuntimeError("Unsupported included router")
                yield from resolve()
            else:yield route
    for route in effective_routes():
        for method in getattr(route,"methods",()) or ():
            key=guard_route_key(method,route.path)
            if key in result:raise ValueError("Duplicate route")
            result[key]=route
    return result

def guard_route_policy(profiles,policies):
    if not isinstance(profiles,GuardProfiles) or not isinstance(policies,dict) or len(policies)>1000:raise ValueError("Invalid route policies")
    result={}
    for key,row in policies.items():
        if not isinstance(key,str):raise ValueError("Invalid route policy key")
        method,sep,path=key.partition(" ")
        if not sep or guard_route_key(method,path)!=key or not isinstance(row,dict) or set(row)!={"profile","mode"} or not profiles.has(row["profile"]) or row["mode"] not in ("required","optional","guest"):raise ValueError("Invalid policy")
        result[key]=dict(row)
    return result

def guard_route_coverage(app,profiles,policies,*,exempt=()):
    routes=guard_route_catalog(app);policy=guard_route_policy(profiles,policies)
    if not isinstance(exempt,(list,tuple)) or len(exempt)>1000 or any(not isinstance(k,str) or k not in routes or k in policy for k in exempt) or len(set(exempt))!=len(exempt):raise ValueError("Invalid exemptions")
    return {"missing":tuple(k for k in routes if k not in policy and k not in exempt),"unknown":tuple(k for k in policy if k not in routes),"covered":tuple(k for k in routes if k in policy)}

def guard_route_require_coverage(app,profiles,policies,**options):
    report=guard_route_coverage(app,profiles,policies,**options)
    if report["missing"] or report["unknown"]:raise RuntimeError("Route policy coverage incomplete")
    return report

def guard_route_required_mutations(profiles,policies):
    rows=guard_route_policy(profiles,policies)
    return tuple(k for k,v in rows.items() if k.split(" ",1)[0] in ("POST","PUT","PATCH","DELETE") and v["mode"]!="required")

def guard_route_policy_changes(profiles,previous,current):
    a,b=guard_route_policy(profiles,previous),guard_route_policy(profiles,current)
    return {"removed":tuple(k for k in a if k not in b),"added":tuple(k for k in b if k not in a),"changed":tuple(k for k in a if k in b and a[k]!=b[k])}

def guard_route_policy_digest(profiles,policies):
    import hashlib,json
    return hashlib.sha256(json.dumps(guard_route_policy(profiles,policies),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def guard_route_policy_confirm(profiles,policies,expected):
    import hmac
    if not isinstance(expected,str) or not expected.isascii() or not hmac.compare_digest(guard_route_policy_digest(profiles,policies),expected):raise ValueError("Route policy changed")
    return guard_route_policy(profiles,policies)

def guard_route_dependency(profiles,policies,method,path):
    rows=guard_route_policy(profiles,policies)
    key=guard_route_key(method,path)
    if key not in rows:raise LookupError("Route policy missing")
    row=rows[key]
    return profiles.dependency(row["profile"],mode=row["mode"])


def guard_named_route_policy(profiles,routes):
    if not isinstance(profiles,GuardProfiles) or not isinstance(routes,dict) or not 1<=len(routes)<=100 or any(not isinstance(k,str) or not k or not isinstance(v,dict) or set(v)!={'profile','mode'} or not profiles.has(v['profile']) or v['mode'] not in ('required','optional','guest') for k,v in routes.items()):raise ValueError('Invalid route policy')
    return {k:dict(v) for k,v in routes.items()}

def guard_route_require_auth(profiles,routes,names):
    rows=guard_named_route_policy(profiles,routes)
    if not isinstance(names,(list,tuple)) or any(k not in rows or rows[k]['mode']!='required' for k in names):raise ValueError('Authentication required')
    return tuple(names)

def guard_route_report(profiles,routes):
    rows=guard_named_route_policy(profiles,routes)
    return {k:{**v,'guards':profiles.guards(v['profile'])} for k,v in rows.items()}

def guard_route_mode_counts(profiles,routes):
    from collections import Counter
    return dict(Counter(v['mode'] for v in guard_named_route_policy(profiles,routes).values()))

def guard_route_profile_usage(profiles,routes):
    rows=guard_named_route_policy(profiles,routes)
    return {k:tuple(n for n,v in rows.items() if v['profile']==k) for k in profiles.names()}

def guard_route_require_guard(profiles,routes,name,guard):
    rows=guard_route_report(profiles,routes)
    if name not in rows or guard not in rows[name]['guards']:raise ValueError('Required guard missing')
    return rows[name]

def guard_route_digest(profiles,routes):
    import hashlib,json
    return hashlib.sha256(json.dumps(guard_route_report(profiles,routes),sort_keys=True).encode()).hexdigest()

def guard_route_verify(profiles,routes,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(guard_route_digest(profiles,routes),digest):raise ValueError('Route policy mismatch')
    return guard_named_route_policy(profiles,routes)

def guard_route_changes(before_profiles,before,after_profiles,after):
    a,b=guard_route_report(before_profiles,before),guard_route_report(after_profiles,after)
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def guard_route_release_gate(before_profiles,before,after_profiles,after):
    a,b=guard_route_report(before_profiles,before),guard_route_report(after_profiles,after)
    if not a.keys()<=b.keys() or any(v['mode']!=b[k]['mode'] or v['guards']!=b[k]['guards'] for k,v in a.items()):raise ValueError('Existing authentication contract changed')
    return guard_named_route_policy(after_profiles,after)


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


def guard_route_resolved_manifest(profiles,policies):
    """Include actual guard ordering as well as profile name and mode."""
    rows=guard_route_policy(profiles,policies)
    return {key:{**row,"guards":tuple(profiles.guards(row["profile"]))}
            for key,row in rows.items()}


def guard_route_resolved_digest(profiles,policies):
    import hashlib,json
    raw=json.dumps(guard_route_resolved_manifest(profiles,policies),sort_keys=True,separators=(",",":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def guard_route_resolved_confirm(profiles,policies,expected):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected):
        raise ValueError("Invalid policy digest")
    if not hmac.compare_digest(expected,guard_route_resolved_digest(profiles,policies)):
        raise ValueError("Resolved route policy changed")
    return guard_route_resolved_manifest(profiles,policies)

def guard_route_installation_report(app,profiles,policies):
    """Compare declared policies to direct dependencies actually installed on each API route."""
    routes=guard_route_catalog(app);rows=guard_route_policy(profiles,policies)
    missing=[];mismatched=[];installed=[]
    for key,policy in rows.items():
        route=routes.get(key)
        if route is None:
            missing.append(key);continue
        expected=(profiles.manager,policy["mode"],profiles.guards(policy["profile"]))
        dependencies=getattr(getattr(route,"dependant",None),"dependencies",())
        contracts=tuple(getattr(d.call,"__pyweb_guard_contract__",None) for d in dependencies)
        recognized=tuple(c for c in contracts if c is not None)
        if not recognized:missing.append(key)
        elif recognized!=(expected,):mismatched.append(key)
        else:installed.append(key)
    return {"missing":tuple(missing),"mismatched":tuple(mismatched),"installed":tuple(installed)}

def guard_route_require_installed(app,profiles,policies):
    report=guard_route_installation_report(app,profiles,policies)
    if report["missing"] or report["mismatched"]:raise RuntimeError("Route guard installation incomplete")
    return report
