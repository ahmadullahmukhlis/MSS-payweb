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
        def walk(name,depth):
            if depth>16: raise ValueError('Middleware nesting exceeds budget')
            if name in self._factories:
                result.append(name)
                if len(result)>64: raise ValueError('Middleware expansion exceeds budget')
            elif name in self._groups:
                for member in self._groups[name]: walk(member,depth+1)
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
        for name in reversed(self.expand(names)):
            app=self.factory(name)(app)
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
