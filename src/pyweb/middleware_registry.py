"""Explicit named ASGI middleware factories and bounded group expansion."""
import re

def _name(name):
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,79}',name): raise ValueError('Invalid middleware name')
    return name

def _selection(names):
    if not isinstance(names,(list,tuple)) or len(names)>64: raise ValueError('Invalid middleware selection')
    return tuple(map(_name,names))

class MiddlewareRegistry:
    def __init__(self):
        self._factories={}
        self._groups={}

    def register(self,name,factory):
        name=_name(name)
        if not callable(factory) or self.has(name): raise ValueError('Invalid or duplicate middleware')
        self._factories[name]=factory
        return self

    def has(self,name):
        name=_name(name)
        return name in self._factories or name in self._groups

    def names(self):
        return tuple(self._factories)

    def group(self,name,members):
        name=_name(name)
        if self.has(name): raise ValueError('Duplicate middleware group')
        selected=_selection(members)
        if not selected or any(not self.has(member) for member in selected): raise ValueError('Unknown middleware member')
        self._groups[name]=selected
        try: self.expand([name])
        except Exception:
            self._groups.pop(name)
            raise
        return self

    def groups(self):
        return dict(self._groups)

    def expand(self,names):
        result=[]
        def walk(name,depth,ancestors=()):
            if name in ancestors:raise ValueError('Middleware group cycle')
            if depth>16: raise ValueError('Middleware nesting exceeds budget')
            if name in self._factories:
                result.append(name)
                if len(result)>64: raise ValueError('Middleware expansion exceeds budget')
            elif name in self._groups:
                for member in self._groups[name]: walk(member,depth+1,(*ancestors,name))
            else: raise KeyError(name)
        for name in _selection(names): walk(name,0)
        return tuple(result)

    def forget(self,name):
        name=_name(name)
        if any(name in group for group in self._groups.values()): raise ValueError('Middleware is referenced by a group')
        if name in self._factories: del self._factories[name]; return True
        if name in self._groups: del self._groups[name]; return True
        return False

    def factory(self,name):
        return self._factories[_name(name)]

    def compose(self,app,names):
        if not callable(app): raise TypeError('Expected ASGI application')
        from .orm_tools import sync_call
        factories=tuple(self.factory(name) for name in self.expand(names))
        for factory in reversed(factories):
            app=sync_call(factory,app)
            if not callable(app): raise TypeError('Middleware must return ASGI application')
        return app

    def catalog(self):
        return {'middleware':self.names(),'groups':self.groups()}

    def is_group(self,name):
        return _name(name) in self._groups

    def is_middleware(self,name):
        return _name(name) in self._factories

    def members(self,name):
        return self._groups[_name(name)]

    def referenced_by(self,name):
        name=_name(name)
        return tuple(group for group,members in self._groups.items() if name in members)

    def register_many(self,factories):
        if not isinstance(factories,dict) or not 1<=len(factories)<=64: raise ValueError('Invalid factories')
        for name,fn in factories.items():
            if self.has(name) or not callable(fn): raise ValueError('Invalid factory')
        self._factories.update(factories)
        return self

    def replace(self,name,factory):
        name=_name(name)
        if name not in self._factories or not callable(factory): raise ValueError('Invalid replacement')
        self._factories[name]=factory
        return self

    def replace_group(self,name,members):
        name=_name(name);members=_selection(members)
        if name not in self._groups or not members or any(not self.has(m) for m in members): raise ValueError('Invalid group')
        previous=self._groups[name];self._groups[name]=members
        try:
            for group in self._groups: self.expand([group])
        except Exception:
            self._groups[name]=previous
            raise
        return self

    def expand_unique(self,names):
        return tuple(dict.fromkeys(self.expand(names)))

    def compose_unique(self,app,names):
        return self.compose(app,self.expand_unique(names))

    def clear(self):
        count=len(self._factories)+len(self._groups)
        self._groups.clear();self._factories.clear()
        return count

    def prepend_to_group(self,name,*members):
        return self.replace_group(name,_selection(members)+self.members(name))

    def append_to_group(self,name,*members):
        return self.replace_group(name,self.members(name)+_selection(members))

    def remove_group_members(self,name,*members):
        selected=set(_selection(members))
        return self.replace_group(name,tuple(m for m in self.members(name) if m not in selected))

    def insert_before(self,name,target,*members):
        existing=self.members(name)
        position=existing.index(_name(target))
        return self.replace_group(name,existing[:position]+_selection(members)+existing[position:])

    def insert_after(self,name,target,*members):
        existing=self.members(name)
        position=existing.index(_name(target))+1
        return self.replace_group(name,existing[:position]+_selection(members)+existing[position:])

    def replace_member(self,name,old,new):
        old,new=_name(old),_name(new)
        existing=self.members(name)
        if old not in existing: raise KeyError(old)
        return self.replace_group(name,tuple(new if m==old else m for m in existing))

    def group_contains(self,name,middleware):
        self.members(name)
        return _name(middleware) in self.expand([name])

    def group_size(self,name):
        self.members(name)
        return len(self.expand([name]))

    def expanded_catalog(self):
        return {name:self.expand([name]) for name in self.groups()}

    def groups_containing(self,middleware):
        middleware=_name(middleware)
        return tuple(name for name in self.groups() if self.group_contains(name,middleware))


    def plan(self, names, *, exclude=(), priority=(), unique=False):
        """Expand groups, exclude named middleware, and stably order prioritized entries."""
        if type(unique) is not bool:
            raise ValueError("Invalid uniqueness policy")
        excluded = set(self.expand(exclude))
        priority = _selection(priority)
        if len(set(priority)) != len(priority) or any(not self.is_middleware(name) for name in priority):
            raise ValueError("Invalid middleware priority")
        rows = [name for name in self.expand(names) if name not in excluded]
        if unique:
            rows = list(dict.fromkeys(rows))
        ranks = {name: index for index, name in enumerate(priority)}
        # Reorder only slots occupied by prioritized middleware.
        ordered = iter(sorted((name for name in rows if name in ranks), key=ranks.__getitem__))
        return tuple(next(ordered) if name in ranks else name for name in rows)

    def compose_plan(self, app, names, **options):
        """Compose a route stack after applying exclusions and priority."""
        return self.compose(app, self.plan(names, **options))


def middleware_order_policy(required=(),before=(),denied=()):
    required=_selection(required);denied=_selection(denied)
    if not isinstance(before,(list,tuple)) or len(before)>64:raise ValueError("Invalid order policy")
    pairs=tuple(_selection(v) for v in before)
    if any(len(v)!=2 or v[0]==v[1] for v in pairs) or set(required)&set(denied):raise ValueError("Invalid constraints")
    return {"required":required,"before":pairs,"denied":denied}

def middleware_order_report(registry,names,policy):
    policy=middleware_order_policy(**policy);rows=registry.expand(names)
    missing=tuple(k for k in policy["required"] if k not in rows)
    denied=tuple(k for k in rows if k in policy["denied"])
    violations=tuple((a,b) for a,b in policy["before"] if a not in rows or b not in rows or max(i for i,k in enumerate(rows) if k==a)>=rows.index(b))
    return {"expanded":rows,"missing":missing,"denied":denied,"violations":violations,"ready":not (missing or denied or violations)}

def middleware_order_require(registry,names,policy):
    report=middleware_order_report(registry,names,policy)
    if not report["ready"]:raise ValueError("Middleware policy rejected")
    return report["expanded"]

def middleware_order_compose(registry,app,names,policy):
    return registry.compose(app,middleware_order_require(registry,names,policy))

def middleware_order_group_report(registry,policies):
    if not isinstance(policies,dict) or len(policies)>64:raise ValueError("Invalid group policies")
    return {k:middleware_order_report(registry,[k],v) for k,v in policies.items()}

def middleware_order_group_require(registry,policies):
    report=middleware_order_group_report(registry,policies)
    if any(not v["ready"] for v in report.values()):raise ValueError("Group policy rejected")
    return report

def middleware_order_replace(registry,name,members,policy):
    previous=registry.members(name)
    registry.replace_group(name,members)
    try:middleware_order_require(registry,[name],policy)
    except Exception:
        registry.replace_group(name,previous);raise
    return registry

def middleware_order_missing(registry,names,policy):
    return middleware_order_report(registry,names,policy)["missing"]

def middleware_order_diff(registry,before,after):
    a,b=registry.expand(before),registry.expand(after)
    return {"added":tuple(k for k in b if k not in a),"removed":tuple(k for k in a if k not in b),"changed":a!=b}

def middleware_order_gate(registry,policies):
    return lambda:all(v["ready"] for v in middleware_order_group_report(registry,policies).values())


def middleware_clone(registry):
    if not isinstance(registry,MiddlewareRegistry): raise TypeError("Expected registry")
    clone=MiddlewareRegistry()
    clone._factories=dict(registry._factories)
    clone._groups=dict(registry._groups)
    for name in clone.groups(): clone.expand([name])
    return clone

def middleware_duplicate_report(registry,names):
    from collections import Counter
    return {k:v for k,v in Counter(registry.expand(names)).items() if v>1}

def middleware_require_unique(registry,names):
    rows=registry.expand(names)
    if len(set(rows))!=len(rows): raise ValueError("Duplicate middleware")
    return rows

def middleware_unused(registry,roots):
    used=set(registry.expand(roots))
    return tuple(k for k in registry.names() if k not in used)

def middleware_group_depth(registry,name):
    registry.expand([name])
    def depth(key):
        return 0 if registry.is_middleware(key) else 1+max(map(depth,registry.members(key)))
    return depth(name)

def middleware_transitive_groups(registry,name):
    registry.expand([name])
    result=[]
    def visit(key):
        if registry.is_group(key) and key not in result:
            result.append(key)
            for member in registry.members(key): visit(member)
    visit(name)
    return tuple(result)

def middleware_registry_compare(before,after):
    a,b=set(before.names()),set(after.names())
    ag,bg=before.groups(),after.groups()
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b)),"changed_factories":tuple(sorted(k for k in a&b if before.factory(k) is not after.factory(k))),"changed_groups":tuple(sorted(k for k in set(ag)|set(bg) if ag.get(k)!=bg.get(k)))}

def middleware_registry_merge(left,right):
    clone=middleware_clone(left)
    if set(clone.names()+tuple(clone.groups())) & set(right.names()+tuple(right.groups())): raise ValueError("Registry names overlap")
    clone._factories.update(right._factories)
    clone._groups.update(right._groups)
    for name in clone.groups(): clone.expand([name])
    return clone

def middleware_without_unused(registry,roots):
    rows=registry.expand(roots)
    result=MiddlewareRegistry()
    result._factories={k:registry.factory(k) for k in dict.fromkeys(rows)}
    needed=set()
    for root in roots: needed.update(middleware_transitive_groups(registry,root))
    result._groups={k:v for k,v in registry.groups().items() if k in needed}
    return result

def middleware_group_plan(registry,updates,policies=None):
    if not isinstance(updates,dict) or len(updates)>64: raise ValueError("Invalid updates")
    clone=middleware_clone(registry)
    prepared={}
    for name,members in updates.items():
        name=_name(name);members=_selection(members)
        if not clone.is_group(name) or not members or any(not clone.has(m) for m in members):
            raise ValueError('Invalid group')
        prepared[name]=members
    clone._groups.update(prepared)
    for name in clone.groups():clone.expand([name])
    if policies is not None: middleware_order_group_require(clone,policies)
    return clone
