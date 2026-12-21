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
